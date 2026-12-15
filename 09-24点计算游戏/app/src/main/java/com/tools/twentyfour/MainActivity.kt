package com.tools.twentyfour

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

    // dp → px，避免高分屏上固定像素高度放不下按密度放大的 sp 文字
    private fun dp(v: Int): Int = (v * resources.displayMetrics.density).toInt()

    private val NAVY = Color.parseColor("#1A237E")
    private val NAVY2 = Color.parseColor("#283593")
    private val ORANGE = Color.parseColor("#FF7043")
    private val GREEN = Color.parseColor("#2E7D32")
    private val RED = Color.parseColor("#C62828")
    private val GRAY = Color.parseColor("#546E7A")
    private val LIGHT = Color.parseColor("#F5F7FA")
    private val LINE = Color.parseColor("#CFD8DC")

    private var modeRandom = true          // true=随机模式, false=破纪录模式
    private var difficulty = 1
    private lateinit var modeRandomBtn: Button
    private lateinit var modeRecordBtn: Button
    private val diffButtons = mutableListOf<Button>()
    private lateinit var bestText: TextView

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val root = ScrollView(this)
        val box = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundColor(Color.parseColor("#EEF2F7"))
            setPadding(48, 40, 48, 40)
        }
        root.addView(box, ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT))
        setContentView(root)

        // 标题
        box.addView(title("24 点计算游戏", 30, NAVY, Gravity.CENTER, 6, 2))
        box.addView(title("四张牌 · 用加减乘除乘方开方算出 24", 15, GRAY, Gravity.CENTER, 0, 18))

        // 玩法说明
        val intro = TextView(this).apply {
            text = "玩法：系统从扑克牌中随机抽 4 张（点数 1-10）。请用牌面数字各一次，" +
                    "通过 + - × ÷ ^(乘方) √(开方) 运算，凑出 24。右侧显示本题共有几种算法，" +
                    "点「答案」可查看全部解法（但查看后本题判负）。乘方如 5²、指数必须是牌面数字；" +
                    "开方如 ²√9=3，根指数也必须是牌面数字。"
            textSize = 14f; setTextColor(Color.parseColor("#37474F"))
            setLineSpacing(2f, 1.15f)
            setBackgroundColor(LIGHT); setPadding(24, 20, 24, 20)
        }
        box.addView(intro, lp(match = true, top = 4, bottom = 16))

        // 模式选择
        box.addView(section("选择模式"))
        val modeRow = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER }
        modeRandomBtn = modeButton("随机模式", true)
        modeRecordBtn = modeButton("破纪录模式", false)
        modeRow.addView(modeRandomBtn, lp(w = 0, weight = 1f, right = 8))
        modeRow.addView(modeRecordBtn, lp(w = 0, weight = 1f, left = 8))
        box.addView(modeRow, lp(match = true, bottom = 4))
        box.addView(TextView(this).apply {
            text = "随机模式随时可退出；破纪录模式答错即本局结束，记录连续答对最高数"
            textSize = 12f; setTextColor(GRAY); gravity = Gravity.CENTER
        }, lp(match = true, bottom = 14))

        // 难度选择
        box.addView(section("难度（1 易 → 9 难）"))
        val diffGrid = GridLayout(this).apply { columnCount = 9 }
        for (i in 1..9) {
            val b = Button(this).apply {
                text = i.toString(); textSize = 16f; typeface = Typeface.DEFAULT_BOLD
                setTextColor(Color.WHITE); background = null
                setBackgroundColor(if (i <= 3) GREEN else if (i <= 6) ORANGE else RED)
                setOnClickListener { selectDifficulty(i) }
            }
            diffButtons.add(b)
            val glp = GridLayout.LayoutParams().apply {
                width = 0; height = dp(58); columnSpec = GridLayout.spec(i - 1, 1f)
                setMargins(dp(3), dp(4), dp(3), dp(4))
            }
            diffGrid.addView(b, glp)
        }
        box.addView(diffGrid, lp(match = true, bottom = 4))
        box.addView(TextView(this).apply {
            text = "1-3级 四则·解法多   4-5级 四则·解法少   6-9级 含乘方开方·解法更少"
            textSize = 12f; setTextColor(GRAY); gravity = Gravity.CENTER
        }, lp(match = true, bottom = 18))

        // 开始按钮
        val start = Button(this).apply {
            text = "开始游戏"; textSize = 20f; typeface = Typeface.DEFAULT_BOLD
            setTextColor(Color.WHITE); setBackgroundColor(NAVY)
            setOnClickListener {
                val intent = Intent(this@MainActivity, GameActivity::class.java).apply {
                    putExtra("modeRandom", modeRandom)
                    putExtra("difficulty", difficulty)
                }
                startActivity(intent)
            }
        }
        box.addView(start, lp(match = true, h = dp(64), top = dp(4), bottom = dp(20)))

        // 纪录
        box.addView(section("破纪录模式 · 历史最高"))
        bestText = TextView(this).apply {
            val best = getSharedPreferences("g24", Context.MODE_PRIVATE).getInt("best", 0)
            text = "$best 题"; textSize = 26f; typeface = Typeface.DEFAULT_BOLD
            setTextColor(ORANGE); gravity = Gravity.CENTER
            setBackgroundColor(LIGHT); setPadding(0, 24, 0, 24)
        }
        box.addView(bestText, lp(match = true, bottom = 20))

        box.addView(TextView(this).apply {
            text = "设计者：散步的哈士奇"; textSize = 12f; setTextColor(GRAY); gravity = Gravity.CENTER
        }, lp(match = true, bottom = 2))
        box.addView(TextView(this).apply {
            text = "退出时自动清空后台程序"; textSize = 12f; setTextColor(GRAY); gravity = Gravity.CENTER
        }, lp(match = true))

        selectDifficulty(1)
        updateModeButtons()
    }

    private fun modeButton(text: String, random: Boolean): Button = Button(this).apply {
        this.text = text; textSize = 16f; typeface = Typeface.DEFAULT_BOLD; tag = random
        setOnClickListener { modeRandom = random; updateModeButtons() }
    }

    private fun updateModeButtons() {
        styleMode(modeRandomBtn, modeRandom)
        styleMode(modeRecordBtn, !modeRandom)
    }

    private fun styleMode(b: Button, selected: Boolean) {
        b.setBackgroundColor(if (selected) NAVY2 else LIGHT)
        b.setTextColor(if (selected) Color.WHITE else GRAY)
    }

    private fun selectDifficulty(d: Int) {
        difficulty = d
        diffButtons.forEachIndexed { idx, b ->
            val on = (idx + 1) == d
            b.alpha = if (on) 1f else 0.45f
            b.scaleX = if (on) 1.08f else 1f
            b.scaleY = if (on) 1.08f else 1f
        }
    }

    override fun onResume() {
        super.onResume()
        val best = getSharedPreferences("g24", Context.MODE_PRIVATE).getInt("best", 0)
        bestText.text = "$best 题"
    }

    override fun onBackPressed() {
        AlertDialog.Builder(this)
            .setTitle("退出游戏")
            .setMessage("确定要退出 24 点计算游戏吗？")
            .setPositiveButton("确定") { _, _ -> finishAndRemoveTask() }
            .setNegativeButton("取消", null)
            .show()
    }

    // ---------- UI 辅助 ----------
    private fun title(text: String, size: Int, color: Int, gravity: Int, top: Int, bottom: Int): TextView =
        TextView(this).apply {
            this.text = text; textSize = size.toFloat(); typeface = Typeface.DEFAULT_BOLD
            setTextColor(color); this.gravity = gravity
        }.also {
            it.layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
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
        return LinearLayout.LayoutParams(width, h, weight).apply {
            setMargins(left, top, right, bottom)
        }
    }
}
