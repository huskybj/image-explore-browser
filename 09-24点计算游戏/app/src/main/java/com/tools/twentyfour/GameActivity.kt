package com.tools.twentyfour

import android.app.Activity
import android.app.AlertDialog
import android.content.Context
import android.graphics.Color
import android.graphics.Typeface
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.text.TextUtils
import android.view.Gravity
import android.view.MotionEvent
import android.view.View
import android.view.ViewGroup
import android.widget.*

import java.util.Random
import kotlin.math.max

class GameActivity : Activity() {

    // dp → px：高分屏上文字(sp)会放大，控件高度必须同步缩放才不会裁字
    private fun dp(v: Int): Int = (v * resources.displayMetrics.density).toInt()

    private val NAVY = Color.parseColor("#1A237E")
    private val NAVY2 = Color.parseColor("#283593")
    private val ORANGE = Color.parseColor("#FF7043")
    private val GREEN = Color.parseColor("#2E7D32")
    private val RED = Color.parseColor("#C62828")
    private val GRAY = Color.parseColor("#546E7A")
    private val LIGHT = Color.parseColor("#F5F7FA")
    private val PLACEHOLDER = Color.parseColor("#90A4AE")
    private val ACTIVE_BG = Color.parseColor("#E3F2FD")

    private var modeRandom: Boolean = true
    private var difficulty: Int = 1
    private var allowPow: Boolean = false
    private val random = Random()

    // 一副牌：四个花色 × 1-10 = 40 张
    private val deck = mutableListOf<Card>().apply {
        for (suit in Card.SUIT_NAMES.indices)
            for (v in 1..10) add(Card(v, suit))
    }

    private lateinit var puzzle: Solver.Puzzle
    private var questionIndex = 1      // 随机模式题号
    private var streak = 0             // 破纪录模式连对
    private var paused = false
    private var transitioning = false  // 换题/结算期间锁定输入，防误触

    // ---------- 可增减的答案提交行 ----------
    private inner class AnswerRow {
        val expr = StringBuilder()
        lateinit var container: LinearLayout
        lateinit var box: TextView
        lateinit var result: TextView
        var checked = false   // 本行是否已判对
    }
    private val rows = mutableListOf<AnswerRow>()
    private var activeIndex = 0
    private val MAX_ROWS = 8
    private lateinit var rowsContainer: LinearLayout
    private val handler = Handler(Looper.getMainLooper())

    private lateinit var cardRow: LinearLayout
    private lateinit var countText: TextView
    private lateinit var pauseMask: FrameLayout
    private lateinit var statusText: TextView

    data class Card(val value: Int, val suit: Int) {
        companion object { val SUIT_NAMES = arrayOf("♠", "♥", "♦", "♣") }
        fun isRed() = suit == 1 || suit == 2
        fun suitChar() = SUIT_NAMES[suit]
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        modeRandom = intent.getBooleanExtra("modeRandom", true)
        difficulty = intent.getIntExtra("difficulty", 1)
        allowPow = Solver.difficultyConfig(difficulty).allowPow

        buildUI()
        newPuzzle()
    }

    private fun buildUI() {
        val root = FrameLayout(this)
        root.setBackgroundColor(Color.parseColor("#EEF2F7"))

        val content = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(24), dp(20), dp(24), dp(20))
        }
        // 用 ScrollView 包裹内容，屏幕再小也能完整滚动查看，杜绝裁字
        val scroll = ScrollView(this)
        scroll.addView(content, ViewGroup.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT))

        // 顶部栏
        val top = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER_VERTICAL }
        val backBtn = smallBtn("‹ 主页", GRAY)
        backBtn.setOnClickListener {
            if (!modeRandom) saveBest()
            finish()
        }
        statusText = TextView(this).apply {
            textSize = 16f; typeface = Typeface.DEFAULT_BOLD; setTextColor(NAVY); gravity = Gravity.CENTER
        }
        val pauseBtn = smallBtn("暂停", NAVY2)
        pauseBtn.setOnClickListener { setPaused(true) }
        top.addView(backBtn, lp(w = 0, weight = 0.8f))
        top.addView(statusText, lp(w = 0, weight = 2f))
        top.addView(pauseBtn, lp(w = 0, weight = 0.8f))
        content.addView(top, lp(match = true, bottom = dp(10)))

        val infoText = TextView(this).apply {
            textSize = 13f; setTextColor(GRAY); gravity = Gravity.CENTER
            text = if (modeRandom) "随机模式 · 难度 $difficulty" else "破纪录模式 · 难度 $difficulty"
        }
        content.addView(infoText, lp(match = true, bottom = dp(10)))

        // 中上方：四张牌（自适应高度，保证数字+花色都完整显示）
        cardRow = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER }
        content.addView(cardRow, lp(match = true, h = dp(120), bottom = dp(8)))

        // 解法数量 + 答案按钮
        val countRow = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER_VERTICAL }
        countText = TextView(this).apply {
            textSize = 17f; typeface = Typeface.DEFAULT_BOLD; setTextColor(GREEN)
            setBackgroundColor(Color.parseColor("#E8F5E9")); setPadding(dp(20), dp(10), dp(20), dp(10))
        }
        val answerBtn = smallBtn("答案", ORANGE)
        answerBtn.setOnClickListener { onAnswerPressed() }
        countRow.addView(countText, lp(w = 0, weight = 2.4f, right = dp(10)))
        countRow.addView(answerBtn, lp(w = 0, weight = 1f))
        content.addView(countRow, lp(match = true, bottom = dp(8)))

        content.addView(hintText("点选一行输入，可加多行分别提交；提交后显示对错"), lp(match = true, bottom = dp(8)))

        // 可增减的答案提交行容器
        rowsContainer = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        content.addView(rowsContainer, lp(match = true))

        val addBtn = Button(this).apply {
            text = "＋ 添加一行"; textSize = 15f; typeface = Typeface.DEFAULT_BOLD
            setTextColor(NAVY2); setBackgroundColor(Color.parseColor("#E8EAF6"))
            setOnClickListener { addRow() }
        }
        content.addView(addBtn, lp(match = true, top = dp(6), bottom = dp(10)))

        // 虚拟键盘
        content.addView(buildKeyboard(), lp(match = true))

        root.addView(scroll, ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT))

        // 暂停遮罩（覆盖全屏）
        pauseMask = FrameLayout(this).apply {
            setBackgroundColor(Color.parseColor("#E61A2233"))
            visibility = View.GONE
            val box = LinearLayout(this@GameActivity).apply {
                orientation = LinearLayout.VERTICAL; gravity = Gravity.CENTER
            }
            val t1 = TextView(this@GameActivity).apply {
                text = "已暂停"; textSize = 34f; typeface = Typeface.DEFAULT_BOLD
                setTextColor(Color.WHITE); gravity = Gravity.CENTER
            }
            val t2 = TextView(this@GameActivity).apply {
                text = "点击下方任意位置继续"; textSize = 16f; setTextColor(Color.WHITE); gravity = Gravity.CENTER
            }
            box.addView(t1); box.addView(t2)
            addView(box, FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT))
            setOnTouchListener { _, e ->
                if (e.action == MotionEvent.ACTION_UP) setPaused(false)
                true
            }
        }
        root.addView(pauseMask, ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT))
        setContentView(root)
    }

    private fun buildKeyboard(): GridLayout {
        val keys = listOf(
            "7", "8", "9", "÷",
            "4", "5", "6", "×",
            "1", "2", "3", "-",
            "(", "0", ")", "+",
            "^", "√", "⌫", "清空"
        )
        val grid = GridLayout(this).apply { columnCount = 4 }
        for ((idx, k) in keys.withIndex()) {
            val b = Button(this).apply {
                text = k; textSize = 18f; typeface = Typeface.DEFAULT_BOLD
                setTextColor(if (k in listOf("÷","×","-","+","^","√","⌫","清空")) Color.WHITE else NAVY)
                setBackgroundColor(when (k) {
                    "⌫", "清空" -> GRAY
                    "÷","×","-","+","^","√" -> NAVY2
                    else -> LIGHT
                })
                setOnClickListener { onKey(k) }
            }
            val glp = GridLayout.LayoutParams().apply {
                width = 0; height = dp(58); columnSpec = GridLayout.spec(idx % 4, 1f)
                setMargins(dp(4), dp(4), dp(4), dp(4))
            }
            grid.addView(b, glp)
        }
        val submit = Button(this).apply {
            text = "提交本行"; textSize = 18f; typeface = Typeface.DEFAULT_BOLD
            setTextColor(Color.WHITE); setBackgroundColor(ORANGE)
            setOnClickListener { if (rows.isNotEmpty()) submitRow(rows[activeIndex]) }
        }
        val glp = GridLayout.LayoutParams().apply {
            width = 0; height = dp(58); columnSpec = GridLayout.spec(0, 4, 1f)
            setMargins(dp(4), dp(4), dp(4), dp(4))
        }
        grid.addView(submit, glp)
        return grid
    }

    // ---------- 增减行 ----------
    private fun addRow() {
        if (paused || transitioning) return
        if (rows.size >= MAX_ROWS) { toast("最多 $MAX_ROWS 行"); return }
        val row = AnswerRow()
        val container = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundColor(Color.WHITE)
            setPadding(dp(12), dp(8), dp(12), dp(8))
        }
        val line = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER_VERTICAL }
        val box = TextView(this).apply {
            textSize = 17f; typeface = Typeface.MONOSPACE; gravity = Gravity.CENTER_VERTICAL
            minHeight = dp(44); setPadding(dp(10), dp(8), dp(10), dp(8))
            setBackgroundColor(LIGHT); setSingleLine(true)
            ellipsize = TextUtils.TruncateAt.START   // 长式子显示末尾（最新输入）
            setOnClickListener { setActive(rows.indexOf(row)) }
        }
        val submit = Button(this).apply {
            text = "提交"; textSize = 13f; typeface = Typeface.DEFAULT_BOLD
            setTextColor(Color.WHITE); setBackgroundColor(ORANGE)
            setOnClickListener { submitRow(row) }
        }
        val del = Button(this).apply {
            text = "×"; textSize = 16f; typeface = Typeface.DEFAULT_BOLD
            setTextColor(Color.WHITE); setBackgroundColor(GRAY)
            setOnClickListener { removeRow(row) }
        }
        line.addView(box, lp(w = 0, weight = 1f, right = dp(6)))
        line.addView(submit, lp(w = dp(66)))
        line.addView(del, lp(w = dp(46)))
        val result = TextView(this).apply {
            textSize = 13f; visibility = View.GONE; setPadding(dp(10), dp(6), dp(10), dp(2))
        }
        container.addView(line, lp(match = true))
        container.addView(result, lp(match = true))
        row.container = container; row.box = box; row.result = result
        rowsContainer.addView(container, lp(match = true, bottom = dp(6)))
        rows.add(row)
        refreshRow(row)
        setActive(rows.size - 1)
    }

    private fun removeRow(row: AnswerRow) {
        if (paused || transitioning) return
        if (rows.size <= 1) { toast("至少保留一行"); return }
        val idx = rows.indexOf(row)
        if (idx < 0) return
        rowsContainer.removeView(row.container)
        rows.removeAt(idx)
        if (activeIndex >= rows.size) activeIndex = rows.size - 1
        setActive(activeIndex)
    }

    private fun setActive(index: Int) {
        if (index !in rows.indices) return
        activeIndex = index
        rows.forEachIndexed { i, r ->
            r.box.setBackgroundColor(if (i == index) ACTIVE_BG else LIGHT)
        }
    }

    private fun refreshRow(row: AnswerRow) {
        row.box.text = if (row.expr.isEmpty()) "（点此行输入运算式）" else prettyInput(row.expr.toString())
        row.box.setTextColor(if (row.expr.isEmpty()) PLACEHOLDER else NAVY)
    }

    private fun onKey(k: String) {
        if (paused || transitioning) return
        if (rows.isEmpty()) return
        val row = rows[activeIndex]
        when (k) {
            "⌫" -> if (row.expr.isNotEmpty()) row.expr.deleteCharAt(row.expr.length - 1)
            "清空" -> row.expr.clear()
            else -> if (row.expr.length < 48 && !row.checked) row.expr.append(k)
        }
        // 表达式变了，清掉旧的结果反馈，允许重新提交
        if (row.checked) row.checked = false
        row.result.visibility = View.GONE
        refreshRow(row)
    }

    // ---------- 判题：每行独立提交并明确回复对错 ----------
    private fun submitRow(row: AnswerRow) {
        if (paused || transitioning || row.checked) return
        if (row.expr.isEmpty()) { showRowResult(row, "请先输入运算式", false); return }
        val check = Solver.checkAnswer(row.expr.toString(), puzzle.cards, allowPow)
        if (check.ok) {
            showRowResult(row, "✓ 正确！结果等于 24", true)
            row.checked = true
            transitioning = true
            if (modeRandom) questionIndex++ else streak++
            updateStatus()
            handler.postDelayed({
                transitioning = false
                newPuzzle()
            }, 900)
        } else {
            showRowResult(row, "✗ ${check.message}", false)
            if (!modeRandom) {
                // 破纪录模式答错本局结束
                transitioning = true
                handler.postDelayed({
                    transitioning = false
                    endRecordGame(check.message)
                }, 900)
            }
        }
    }

    private fun showRowResult(row: AnswerRow, msg: String, ok: Boolean) {
        row.result.text = msg
        row.result.setTextColor(if (ok) GREEN else RED)
        row.result.visibility = View.VISIBLE
    }

    private fun prettyInput(s: String): String = s.replace("*", "×").replace("/", "÷")

    private fun newPuzzle() {
        puzzle = Solver.generatePuzzle(difficulty, deck.map { it.value }, random)
        // 清空所有行，重置为一行
        rowsContainer.removeAllViews()
        rows.clear()
        activeIndex = 0
        addRow()
        renderCards()
        countText.text = "共 ${puzzle.solutions.size} 种算法"
        updateStatus()
    }

    private fun renderCards() {
        cardRow.removeAllViews()
        val usedSuits = mutableSetOf<Int>()
        puzzle.cards.forEach { v ->
            val avail = (0..3).filter { !usedSuits.contains(it) }
            val s = if (avail.isNotEmpty()) avail[random.nextInt(avail.size)] else random.nextInt(4)
            usedSuits.add(s)
            cardRow.addView(buildCardView(Card(v, s)), lp(w = 0, weight = 1f, left = dp(6), right = dp(6)))
        }
    }

    private fun buildCardView(card: Card): LinearLayout {
        val col = if (card.isRed()) RED else Color.parseColor("#212121")
        return LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundColor(Color.WHITE)
            setPadding(dp(8), dp(10), dp(8), dp(10))
            elevation = 6f
        }.also { box ->
            val num = TextView(this).apply {
                text = card.value.toString(); textSize = 30f; typeface = Typeface.DEFAULT_BOLD
                setTextColor(col); gravity = Gravity.CENTER
            }
            val suit = TextView(this).apply {
                text = card.suitChar(); textSize = 34f; setTextColor(col); gravity = Gravity.CENTER
                includeFontPadding = false
            }
            box.addView(num, lp(match = true, h = 0, weight = 1f))
            box.addView(suit, lp(match = true, h = 0, weight = 1f))
        }
    }

    private fun updateStatus() {
        statusText.text = if (modeRandom) "第 $questionIndex 题" else "连对 $streak 题"
    }

    private fun endRecordGame(reason: String) {
        val best = saveBest()
        val isNew = streak >= best && streak > 0
        val msg = "本局结束（$reason）\n\n本局连续答对：$streak 题\n历史最高：$best 题" +
                (if (isNew) "\n\n★ 新纪录！" else "")
        AlertDialog.Builder(this)
            .setTitle("破纪录模式")
            .setMessage(msg)
            .setCancelable(false)
            .setPositiveButton("再来一局") { _, _ ->
                streak = 0; updateStatus(); newPuzzle()
            }
            .setNegativeButton("返回主页") { _, _ -> finish() }
            .show()
    }

    private fun saveBest(): Int {
        val sp = getSharedPreferences("g24", Context.MODE_PRIVATE)
        val old = sp.getInt("best", 0)
        if (streak > old) sp.edit().putInt("best", streak).apply()
        return max(old, streak)
    }

    // ---------- 按答案键：显示解法，同时本题判负 ----------
    private fun onAnswerPressed() {
        if (paused || transitioning) return
        transitioning = true
        val sols = puzzle.solutions
        val sv = ScrollView(this)
        val box = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL; setPadding(dp(40), dp(20), dp(40), dp(20))
        }
        val head = TextView(this).apply {
            text = "本题共有 ${sols.size} 种算法\n（查看后本题判负）"; textSize = 18f
            typeface = Typeface.DEFAULT_BOLD; setTextColor(RED); gravity = Gravity.CENTER
            setPadding(0, 0, 0, dp(16))
        }
        box.addView(head)
        sols.forEachIndexed { idx, s ->
            val t = TextView(this).apply {
                text = "${idx + 1}.  ${Solver.pretty(s)} = 24"
                textSize = 17f; setTextColor(Color.parseColor("#263238"))
                setPadding(dp(12), dp(12), dp(12), dp(12))
                setBackgroundColor(if (idx % 2 == 0) LIGHT else Color.WHITE)
            }
            box.addView(t)
        }
        val note = TextView(this).apply {
            text = "乘方用上标显示（如 5²），开方如 ²√9=3"; textSize = 12f
            setTextColor(GRAY); setPadding(dp(12), dp(16), dp(12), dp(4))
        }
        box.addView(note)
        sv.addView(box, ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT))

        AlertDialog.Builder(this)
            .setTitle("全部解法")
            .setView(sv)
            .setPositiveButton("知道了", null)
            .setOnDismissListener {
                if (transitioning) {
                    transitioning = false
                    if (modeRandom) {
                        questionIndex++
                        updateStatus()
                        toast("本题判负，已出新题")
                        newPuzzle()
                    } else {
                        endRecordGame("查看了答案")
                    }
                }
            }
            .show()
    }

    private fun setPaused(on: Boolean) {
        paused = on
        pauseMask.visibility = if (on) View.VISIBLE else View.GONE
    }

    override fun onPause() {
        super.onPause()
        setPaused(true)
    }

    override fun onBackPressed() {
        if (paused) { setPaused(false); return }
        if (!modeRandom) saveBest()
        finish()
    }

    private fun toast(msg: String) = Toast.makeText(this, msg, Toast.LENGTH_SHORT).show()

    private fun smallBtn(text: String, color: Int): Button = Button(this).apply {
        this.text = text; textSize = 14f; typeface = Typeface.DEFAULT_BOLD
        setTextColor(Color.WHITE); setBackgroundColor(color)
    }

    private fun hintText(text: String): TextView = TextView(this).apply {
        this.text = text; textSize = 12f; setTextColor(GRAY); gravity = Gravity.CENTER
    }

    private fun lp(
        match: Boolean = false, w: Int = -2, h: Int = -2, weight: Float = 0f,
        top: Int = 0, bottom: Int = 0, left: Int = 0, right: Int = 0
    ): LinearLayout.LayoutParams {
        val width = if (match) ViewGroup.LayoutParams.MATCH_PARENT else w
        return LinearLayout.LayoutParams(width, h, weight).apply { setMargins(left, top, right, bottom) }
    }
}
