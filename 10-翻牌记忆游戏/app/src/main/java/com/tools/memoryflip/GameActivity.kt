package com.tools.memoryflip

import android.app.Activity
import android.app.AlertDialog
import android.content.Context
import android.graphics.Color
import android.graphics.Typeface
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.os.SystemClock
import android.view.Gravity
import android.view.MotionEvent
import android.view.View
import android.view.ViewGroup
import android.widget.*

class GameActivity : Activity() {

    private fun dp(v: Int): Int = (v * resources.displayMetrics.density).toInt()

    private val NAVY = Color.parseColor("#1A237E")
    private val NAVY2 = Color.parseColor("#283593")
    private val ORANGE = Color.parseColor("#FF7043")
    private val GREEN = Color.parseColor("#2E7D32")
    private val GRAY = Color.parseColor("#546E7A")

    private var grid = 4
    private var timed = true
    private var libs = intArrayOf(CardArt.LIB_POKE)
    private lateinit var logic: GameLogic
    private lateinit var board: BoardView

    private lateinit var statusText: TextView
    private lateinit var progressText: TextView
    private lateinit var pauseMask: View

    private var paused = false
    private var started = false          // 计时是否已启动（首翻触发）
    private var finished = false
    private var elapsedMs = 0L           // 累计用时（暂停期间不计）
    private var runningSince = 0L        // 本段计时开始的系统时刻
    private val handler = Handler(Looper.getMainLooper())
    private val tick = object : Runnable {
        override fun run() {
            if (!paused && !finished && started) {
                elapsedMs = accumulated() + (SystemClock.elapsedRealtime() - runningSince)
                statusText.text = "⏱ ${fmtTime(elapsedMs)}"
            }
            handler.postDelayed(this, 100)
        }
    }
    private var accumulatedMs = 0L       // 已结算的累计（每次暂停时加总）
    private fun accumulated(): Long = accumulatedMs

    companion object {
        fun fmtTime(ms: Long): String {
            val totalSec = ms / 1000
            val m = totalSec / 60
            val s = totalSec % 60
            val cs = (ms % 1000) / 100
            return "%02d:%02d.%d".format(m, s, cs)
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        libs = intent.getIntArrayExtra("libs") ?: intArrayOf(CardArt.LIB_POKE)
        grid = intent.getIntExtra("grid", 4)
        timed = intent.getBooleanExtra("timed", true)
        if (libs.isEmpty()) libs = intArrayOf(CardArt.LIB_POKE)

        buildUI()
        startNewGame()
        handler.post(tick)
    }

    private fun buildUI() {
        val root = FrameLayout(this)
        root.setBackgroundColor(Color.parseColor("#EEF2F7"))

        val content = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(24), dp(20), dp(24), dp(24))
        }
        val scroll = ScrollView(this)
        scroll.addView(content, ViewGroup.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT))

        // 顶部栏
        val top = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER_VERTICAL
        }
        val backBtn = smallBtn("‹ 主页", GRAY)
        backBtn.setOnClickListener { finish() }
        statusText = TextView(this).apply {
            textSize = 17f; typeface = Typeface.DEFAULT_BOLD; setTextColor(NAVY); gravity = Gravity.CENTER
            text = if (timed) "⏱ 00:00.0" else "∞ 无限模式"
        }
        val pauseBtn = smallBtn("暂停", NAVY2)
        pauseBtn.setOnClickListener { setPaused(true) }
        top.addView(backBtn, lp(w = 0, weight = 0.9f))
        top.addView(statusText, lp(w = 0, weight = 2.2f))
        top.addView(pauseBtn, lp(w = 0, weight = 0.9f))
        content.addView(top, lp(match = true, bottom = dp(8)))

        progressText = TextView(this).apply {
            textSize = 15f; setTextColor(GREEN); gravity = Gravity.CENTER; typeface = Typeface.DEFAULT_BOLD
        }
        content.addView(progressText, lp(match = true, bottom = dp(10)))

        // 棋盘：正方形，占满宽度
        board = BoardView(this).apply {
            layoutParams = LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT)
        }
        board.onFlipResult = { result -> onFlip(result) }
        content.addView(board, lp(match = true))

        content.addView(TextView(this).apply {
            text = if (grid % 2 == 1) "提示：中间★是固定主题牌，不用配对" else "提示：翻开两张相同的牌即可配对"
            textSize = 12f; setTextColor(GRAY); gravity = Gravity.CENTER
        }, lp(match = true, top = dp(12)))

        root.addView(scroll, ViewGroup.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT))

        // 暂停遮罩：深色半透明，完全盖住游戏画面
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
                text = "游戏画面已遮盖 · 点击任意处继续"; textSize = 15f
                setTextColor(Color.parseColor("#CFD8DC")); gravity = Gravity.CENTER
            }
            val resume = Button(this@GameActivity).apply {
                text = "点击继续"; textSize = 18f; typeface = Typeface.DEFAULT_BOLD
                setTextColor(Color.WHITE); setBackgroundColor(ORANGE)
            }
            box.addView(t1); box.addView(t2); box.addView(resume, lp(w = dp(180), top = dp(24)))
            addView(box, FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT))
            setOnTouchListener { _, e ->
                if (e.action == MotionEvent.ACTION_UP) setPaused(false)
                true
            }
        }
        root.addView(pauseMask, ViewGroup.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT))
        setContentView(root)

        // 棋盘正方形：测量宽度后设为同高度
        board.post {
            val w = board.width
            if (w > 0) board.layoutParams = LinearLayout.LayoutParams(w, w)
        }
    }

    private fun startNewGame() {
        logic = GameLogic.build(grid, libs.toList())
        board.bindGame(logic)
        finished = false
        started = false
        paused = false
        elapsedMs = 0L
        accumulatedMs = 0L
        statusText.text = if (timed) "⏱ 00:00.0（翻牌开始）" else "∞ 无限模式"
        updateProgress()
    }

    private fun updateProgress() {
        progressText.text = "已配对 ${logic.matchedCount} / ${logic.pairs} 对"
    }

    private fun onFlip(result: Int) {
        if (paused || finished) return
        // 首翻启动计时
        if (!started && timed && (result == 1 || result == 2 || result == 3 || result == 4)) {
            started = true
            runningSince = SystemClock.elapsedRealtime()
        }
        when (result) {
            3 -> { updateProgress(); toast("配对成功！") }
            5 -> { updateProgress(); onFinished() }
        }
    }

    private fun onFinished() {
        finished = true
        val isNew = if (timed) {
            elapsedMs = accumulatedMs + (SystemClock.elapsedRealtime() - runningSince)
            saveBest(elapsedMs)
        } else false

        val msg = if (timed) {
            "全部配对完成！\n\n本局用时：${fmtTime(elapsedMs)}" +
                    (if (isNew) "\n\n★ 新纪录！" else "")
        } else {
            "全部配对完成！\n\n无限模式不计时、不记成绩。"
        }
        AlertDialog.Builder(this)
            .setTitle("恭喜过关")
            .setMessage(msg)
            .setCancelable(false)
            .setPositiveButton("再来一局") { _, _ -> startNewGame() }
            .setNegativeButton("返回主页") { _, _ -> finish() }
            .show()
    }

    private fun saveBest(ms: Long): Boolean {
        val sp = getSharedPreferences("mf", Context.MODE_PRIVATE)
        val key = "best_${grid}x${grid}"
        val old = sp.getLong(key, 0L)
        return if (old == 0L || ms < old) {
            sp.edit().putLong(key, ms).apply()
            true
        } else false
    }

    private fun setPaused(on: Boolean) {
        if (finished) return
        if (on && !paused) {
            // 暂停：结算本段计时
            if (started && timed) {
                accumulatedMs += SystemClock.elapsedRealtime() - runningSince
            }
            paused = true
        } else if (!on && paused) {
            // 继续：重新起一段
            if (started && timed) runningSince = SystemClock.elapsedRealtime()
            paused = false
        }
        pauseMask.visibility = if (on) View.VISIBLE else View.GONE
    }

    override fun onPause() {
        super.onPause()
        setPaused(true)
    }

    override fun onBackPressed() {
        if (paused) { setPaused(false); return }
        finish()
    }

    override fun onDestroy() {
        handler.removeCallbacks(tick)
        super.onDestroy()
    }

    private fun toast(msg: String) = Toast.makeText(this, msg, Toast.LENGTH_SHORT).show()

    private fun smallBtn(text: String, color: Int): Button = Button(this).apply {
        this.text = text; textSize = 14f; typeface = Typeface.DEFAULT_BOLD
        setTextColor(Color.WHITE); setBackgroundColor(color)
    }

    private fun lp(
        match: Boolean = false, w: Int = -2, h: Int = -2, weight: Float = 0f,
        top: Int = 0, bottom: Int = 0, left: Int = 0, right: Int = 0
    ): LinearLayout.LayoutParams {
        val width = if (match) ViewGroup.LayoutParams.MATCH_PARENT else w
        return LinearLayout.LayoutParams(width, h, weight).apply { setMargins(left, top, right, bottom) }
    }
}
