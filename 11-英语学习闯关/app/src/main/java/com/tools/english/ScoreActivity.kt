package com.tools.english

import android.app.Activity
import android.graphics.Color
import android.graphics.Typeface
import android.os.Bundle
import android.view.Gravity
import android.view.ViewGroup
import android.widget.*

/** 成绩查询：打卡天数/小红花/最高关/正确率 + 近14天日历 */
class ScoreActivity : Activity() {
    private val NAVY = Color.parseColor("#1A237E")
    private val GREEN = Color.parseColor("#2E7D32")
    private val RED = Color.parseColor("#C62828")
    private val ORANGE = Color.parseColor("#EF6C00")
    private val PURPLE = Color.parseColor("#6A1B9A")
    private val GRAY = Color.parseColor("#546E7A")

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val scroll = ScrollView(this)
        val box = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(UIKit.dp(this@ScoreActivity,20), UIKit.dp(this@ScoreActivity,16),
                UIKit.dp(this@ScoreActivity,20), UIKit.dp(this@ScoreActivity,16))
        }
        scroll.addView(box, ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT))
        setContentView(scroll)

        box.addView(UIKit.title(this, "学习成就", 24f, NAVY), UIKit.lp(this, bottom = 16))

        val stats = listOf(
            Triple("连续打卡", "${DataStore.streak()} 天", GREEN),
            Triple("小红花", "${DataStore.flowers()} 朵", RED),
            Triple("单词最高关", "${DataStore.bestLevel} 关", ORANGE),
            Triple("今日已闯", "${DataStore.todayLevel()} 关", ORANGE),
            Triple("语法正确率", "${DataStore.grammarRate()} %（${DataStore.grammarCorrect()}/${DataStore.grammarTotal()}）", PURPLE)
        )
        for ((label, value, color) in stats) {
            val card = LinearLayout(this).apply {
                orientation = LinearLayout.VERTICAL
                setBackgroundColor(Color.WHITE); elevation = 2f
                setPadding(UIKit.dp(this@ScoreActivity,14), UIKit.dp(this@ScoreActivity,12),
                    UIKit.dp(this@ScoreActivity,14), UIKit.dp(this@ScoreActivity,12))
            }
            card.addView(UIKit.label(this, label, 14f, GRAY).apply { gravity = Gravity.LEFT }, UIKit.lp(this, bottom = 4))
            card.addView(UIKit.label(this, value, 24f, color).apply { gravity = Gravity.LEFT; typeface = Typeface.DEFAULT_BOLD })
            box.addView(card, UIKit.lp(this, bottom = 10))
        }

        box.addView(UIKit.label(this, "近 14 天打卡：", 15f, NAVY).apply { typeface = Typeface.DEFAULT_BOLD },
            UIKit.lp(this, top = 8, bottom = 10))
        val grid = GridLayout(this).apply { columnCount = 7 }
        for (i in 0 until 14) {
            val done = DataStore.checkedOn(i)
            val dot = TextView(this).apply {
                text = if (done) "✓" else "·"; textSize = 16f; gravity = Gravity.CENTER
                setTextColor(Color.WHITE); typeface = Typeface.DEFAULT_BOLD
                background = android.graphics.drawable.ShapeDrawable(android.graphics.drawable.shapes.OvalShape()).apply {
                    paint.color = if (done) GREEN else Color.parseColor("#CFD8DC")
                }
            }
            grid.addView(dot, ViewGroup.LayoutParams(UIKit.dp(this,36), UIKit.dp(this,36)))
        }
        box.addView(grid, UIKit.lp(this, bottom = 12))
        box.addView(UIKit.title(this, "连续 10 天 = 1 朵小红花", 14f, RED, false), UIKit.lp(this, top = 6))

        // 闯关历史
        val history = DataStore.levelHistory()
        if (history.isNotEmpty()) {
            box.addView(UIKit.label(this, "闯关记录：", 15f, NAVY).apply { typeface = Typeface.DEFAULT_BOLD },
                UIKit.lp(this, top = 16, bottom = 8))
            history.take(7).forEach { (date, lv) ->
                box.addView(UIKit.label(this, "$date　闯 $lv 关", 13f, GRAY).apply { gravity = Gravity.LEFT },
                    UIKit.lp(this, bottom = 4))
            }
        }
    }

    override fun onBackPressed() { finish() }
}
