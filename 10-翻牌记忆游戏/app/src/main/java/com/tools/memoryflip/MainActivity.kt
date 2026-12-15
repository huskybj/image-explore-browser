package com.tools.memoryflip

import android.app.Activity
import android.app.AlertDialog
import android.content.Context
import android.content.Intent
import android.graphics.Color
import android.graphics.Typeface
import android.os.Bundle
import android.view.Gravity
import android.view.ViewGroup
import android.widget.*

class MainActivity : Activity() {

    private fun dp(v: Int): Int = (v * resources.displayMetrics.density).toInt()

    private val NAVY = Color.parseColor("#1A237E")
    private val NAVY2 = Color.parseColor("#283593")
    private val ORANGE = Color.parseColor("#FF7043")
    private val GREEN = Color.parseColor("#2E7D32")
    private val GRAY = Color.parseColor("#546E7A")
    private val LIGHT = Color.parseColor("#F5F7FA")

    private val selectedLibs = mutableSetOf<Int>(1, 2)   // 默认麻将 + 羊了个羊风格
    private val libButtons = mutableListOf<Button>()
    private val sizeButtons = mutableListOf<Button>()
    private var gridSize = 4
    private var timedMode = true
    private lateinit var bestText: TextView
    private lateinit var modeTimed: Button
    private lateinit var modeEndless: Button

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val scroll = ScrollView(this)
        val box = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundColor(Color.parseColor("#EEF2F7"))
            setPadding(dp(40), dp(36), dp(40), dp(36))
        }
        scroll.addView(box, ViewGroup.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT))
        setContentView(scroll)

        box.addView(title("翻牌记忆游戏", 28, NAVY, Gravity.CENTER, 0, dp(6)))
        box.addView(title("翻开两张，找出相同的图案配对", 14, GRAY, Gravity.CENTER, 0, dp(18)))

        // ---------- ① 图案选择 ----------
        box.addView(section("① 选择图案（可多选 1-4 类）"))
        val libNames = CardArt.LIB_NAMES
        for (i in 0 until CardArt.LIB_COUNT) {
            val b = Button(this).apply {
                text = if (selectedLibs.contains(i)) "✓  ${libNames[i]}" else "○  ${libNames[i]}"
                textSize = 15f; typeface = Typeface.DEFAULT_BOLD
                setTextColor(if (selectedLibs.contains(i)) Color.WHITE else GRAY)
                setBackgroundColor(if (selectedLibs.contains(i)) libColor(i) else LIGHT)
                setOnClickListener {
                    if (selectedLibs.contains(i)) {
                        if (selectedLibs.size > 1) selectedLibs.remove(i)
                        else toast("至少选一类图案")
                    } else selectedLibs.add(i)
                    refreshLibButtons()
                }
            }
            libButtons.add(b)
            box.addView(b, lp(match = true, bottom = dp(8)))
        }

        // ---------- ② 网格大小 ----------
        box.addView(section("② 总图大小（正方形 2×2 ~ 10×10）"), lp(match = true, top = dp(10)))
        val sizeGrid = GridLayout(this).apply { columnCount = 5 }
        for (n in 2..10) {
            val b = Button(this).apply {
                text = "${n}×${n}"; textSize = 14f; typeface = Typeface.DEFAULT_BOLD
                setTextColor(Color.WHITE); setBackgroundColor(if (n == gridSize) ORANGE else NAVY2)
                alpha = if (n == gridSize) 1f else 0.55f
                setOnClickListener { gridSize = n; refreshSizeButtons(); refreshBest() }
            }
            sizeButtons.add(b)
            val glp = GridLayout.LayoutParams().apply {
                width = 0; height = dp(52); columnSpec = GridLayout.spec((n - 2) % 5, 1f)
                setMargins(dp(4), dp(4), dp(4), dp(4))
            }
            sizeGrid.addView(b, glp)
        }
        box.addView(sizeGrid, lp(match = true, top = dp(4), bottom = dp(6)))
        box.addView(TextView(this).apply {
            text = "偶数网格全部配对；奇数网格中心为固定主题牌（免配对）"
            textSize = 12f; setTextColor(GRAY); gravity = Gravity.CENTER
        }, lp(match = true, bottom = dp(10)))

        // ---------- ③ 模式 ----------
        box.addView(section("③ 游戏模式"))
        val modeRow = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
        modeTimed = modeButton("⏱ 计时模式", true)
        modeEndless = modeButton("∞ 无限模式", false)
        modeRow.addView(modeTimed, lp(w = 0, weight = 1f, right = dp(6)))
        modeRow.addView(modeEndless, lp(w = 0, weight = 1f, left = dp(6)))
        box.addView(modeRow, lp(match = true, top = dp(2), bottom = dp(6)))
        box.addView(TextView(this).apply {
            text = "计时：首翻开始计时、完成存最佳纪录；无限：不计时不记成绩，随便翻"
            textSize = 12f; setTextColor(GRAY); gravity = Gravity.CENTER
        }, lp(match = true, bottom = dp(16)))

        // ---------- 开始 ----------
        val start = Button(this).apply {
            text = "开始游戏"; textSize = 21f; typeface = Typeface.DEFAULT_BOLD
            setTextColor(Color.WHITE); setBackgroundColor(GREEN)
            setOnClickListener {
                val intent = Intent(this@MainActivity, GameActivity::class.java).apply {
                    putExtra("libs", selectedLibs.toIntArray())
                    putExtra("grid", gridSize)
                    putExtra("timed", timedMode)
                }
                startActivity(intent)
            }
        }
        box.addView(start, lp(match = true, h = dp(62), bottom = dp(14)))

        // ---------- 纪录 ----------
        box.addView(section("最佳纪录（计时模式）"))
        bestText = TextView(this).apply {
            textSize = 20f; typeface = Typeface.DEFAULT_BOLD
            setTextColor(ORANGE); gravity = Gravity.CENTER
            setBackgroundColor(LIGHT); setPadding(0, dp(20), 0, dp(20))
        }
        box.addView(bestText, lp(match = true, top = dp(4), bottom = dp(16)))

        box.addView(TextView(this).apply {
            text = "设计者：散步的哈士奇"; textSize = 12f; setTextColor(GRAY); gravity = Gravity.CENTER
        }, lp(match = true, bottom = dp(2)))
        box.addView(TextView(this).apply {
            text = "退出时自动清空后台程序"; textSize = 12f; setTextColor(GRAY); gravity = Gravity.CENTER
        }, lp(match = true))

        refreshModeButtons()
        refreshBest()
    }

    private fun libColor(i: Int): Int = when (i) {
        CardArt.LIB_POKE -> Color.parseColor("#D32F2F")
        CardArt.LIB_MAHJONG -> GREEN
        CardArt.LIB_YANG -> ORANGE
        CardArt.LIB_FRUIT -> NAVY2
        else -> GRAY
    }

    private fun refreshLibButtons() {
        libButtons.forEachIndexed { i, b ->
            val on = selectedLibs.contains(i)
            b.text = if (on) "✓  ${CardArt.LIB_NAMES[i]}" else "○  ${CardArt.LIB_NAMES[i]}"
            b.setTextColor(if (on) Color.WHITE else GRAY)
            b.setBackgroundColor(if (on) libColor(i) else LIGHT)
        }
    }

    private fun refreshSizeButtons() {
        sizeButtons.forEachIndexed { idx, b ->
            val n = idx + 2
            b.setBackgroundColor(if (n == gridSize) ORANGE else NAVY2)
            b.alpha = if (n == gridSize) 1f else 0.55f
        }
    }

    private fun modeButton(text: String, timed: Boolean): Button = Button(this).apply {
        this.text = text; textSize = 15f; typeface = Typeface.DEFAULT_BOLD
        setOnClickListener { timedMode = timed; refreshModeButtons() }
    }

    private fun refreshModeButtons() {
        fun style(b: Button, on: Boolean) {
            b.setTextColor(if (on) Color.WHITE else GRAY)
            b.setBackgroundColor(if (on) NAVY2 else LIGHT)
        }
        style(modeTimed, timedMode); style(modeEndless, !timedMode)
    }

    private fun refreshBest() {
        val sp = getSharedPreferences("mf", Context.MODE_PRIVATE)
        val ms = sp.getLong("best_${gridSize}x${gridSize}", 0L)
        bestText.text = if (ms > 0) "${gridSize}×${gridSize} 最佳：${GameActivity.fmtTime(ms)}" else "${gridSize}×${gridSize} 暂无纪录"
    }

    override fun onResume() {
        super.onResume()
        refreshBest()
        refreshModeButtons()
    }

    override fun onBackPressed() {
        AlertDialog.Builder(this)
            .setTitle("退出游戏")
            .setMessage("确定要退出翻牌记忆游戏吗？")
            .setPositiveButton("确定") { _, _ -> finishAndRemoveTask() }
            .setNegativeButton("取消", null)
            .show()
    }

    private fun toast(msg: String) = Toast.makeText(this, msg, Toast.LENGTH_SHORT).show()

    // ---------- UI 辅助 ----------
    private fun title(text: String, size: Int, color: Int, gravity: Int, top: Int, bottom: Int): TextView =
        TextView(this).apply {
            this.text = text; textSize = size.toFloat(); typeface = Typeface.DEFAULT_BOLD
            setTextColor(color); this.gravity = gravity
            layoutParams = LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                setMargins(0, top, 0, bottom)
            }
        }

    private fun section(text: String): TextView = TextView(this).apply {
        this.text = text; textSize = 17f; typeface = Typeface.DEFAULT_BOLD; setTextColor(NAVY)
    }

    private fun lp(
        match: Boolean = false, w: Int = -2, h: Int = -2, weight: Float = 0f,
        top: Int = 0, bottom: Int = 0, left: Int = 0, right: Int = 0
    ): LinearLayout.LayoutParams {
        val width = if (match) ViewGroup.LayoutParams.MATCH_PARENT else w
        return LinearLayout.LayoutParams(width, h, weight).apply { setMargins(left, top, right, bottom) }
    }
}
