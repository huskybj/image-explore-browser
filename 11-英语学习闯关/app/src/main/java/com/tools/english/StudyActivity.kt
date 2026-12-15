package com.tools.english

import android.app.Activity
import android.app.AlertDialog
import android.content.Intent
import android.graphics.Color
import android.os.Bundle
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.widget.*
import kotlin.random.Random

/** 每日打卡：先学习今日N词的释义，学完进入背诵测试 */
class StudyActivity : Activity() {
    private val NAVY = Color.parseColor("#1A237E")
    private val GREEN = Color.parseColor("#2E7D32")
    private val GRAY = Color.parseColor("#546E7A")
    private val ORANGE = Color.parseColor("#EF6C00")

    private lateinit var wordText: TextView
    private lateinit var phText: TextView
    private lateinit var meanText: TextView
    private lateinit var progressText: TextView
    private lateinit var sensesText: TextView
    private var todayWords: List<Word> = emptyList()
    private var idx = 0

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(UIKit.dp(this@StudyActivity,20), UIKit.dp(this@StudyActivity,16),
                UIKit.dp(this@StudyActivity,20), UIKit.dp(this@StudyActivity,16))
        }
        setContentView(root)

        root.addView(UIKit.title(this, "每日打卡 · 学习", 21f, NAVY))
        progressText = UIKit.title(this, "", 16f, GREEN, false)
        root.addView(progressText, UIKit.lp(this, top = 4, bottom = 12))
        root.addView(UIKit.title(this, "先熟悉单词释义，学完开始背诵", 13f, GRAY, false), UIKit.lp(this, bottom = 14))

        // 单词卡
        val card = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundColor(Color.WHITE); elevation = 4f
            setPadding(UIKit.dp(this@StudyActivity,16), UIKit.dp(this@StudyActivity,24),
                UIKit.dp(this@StudyActivity,16), UIKit.dp(this@StudyActivity,24))
        }
        wordText = UIKit.title(this, "", 36f, NAVY)
        phText = UIKit.title(this, "", 17f, GRAY, false)
        meanText = UIKit.title(this, "", 20f, Color.parseColor("#212121"))
        meanText.gravity = Gravity.LEFT
        sensesText = UIKit.title(this, "", 14f, ORANGE, false)
        sensesText.gravity = Gravity.LEFT
        card.addView(wordText, UIKit.lp(this, bottom = 6))
        card.addView(phText, UIKit.lp(this, bottom = 20))
        card.addView(View(this).apply { setBackgroundColor(Color.parseColor("#E0E0E0")) },
            UIKit.lp(this, h = 1, bottom = 16))
        card.addView(meanText, UIKit.lp(this, bottom = 14))
        card.addView(sensesText)
        root.addView(card, UIKit.lp(this, w = ViewGroup.LayoutParams.MATCH_PARENT))

        val navRow = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER }
        val prev = UIKit.button(this, "← 上一个", GREEN, 16f).apply { setTextColor(GREEN); setBackgroundColor(Color.parseColor("#E8F5E9")) }
        val next = UIKit.button(this, "下一个 →", GREEN, 16f).apply { setTextColor(GREEN); setBackgroundColor(Color.parseColor("#E8F5E9")) }
        prev.setOnClickListener { if (idx > 0) { idx--; show() } }
        next.setOnClickListener { if (idx < todayWords.size - 1) { idx++; show() } }
        navRow.addView(prev, UIKit.lp(this, w = 0).apply { weight = 1f })
        navRow.addView(next, UIKit.lp(this, w = 0, left = 8).apply { weight = 1f })
        root.addView(navRow, UIKit.lp(this, top = 20))

        val startBtn = UIKit.button(this, "学完了，开始背诵打卡", GREEN, 19f)
        startBtn.setOnClickListener {
            Intent(this, ReciteActivity::class.java).apply {
                putExtra("words", todayWords.map { it.w }.toTypedArray())
                startActivity(this)
            }
        }
        root.addView(startBtn, UIKit.lp(this, top = 20))

        root.addView(UIKit.title(this, "连续打卡 ${DataStore.streak()} 天 · 小红花 ${DataStore.flowers()} 朵", 13f, ORANGE, false),
            UIKit.lp(this, top = 16))
        root.addView(UIKit.title(this, "每连续 10 天奖励 1 朵小红花", 12f, GRAY, false), UIKit.lp(this, top = 2))

        // 抽今日N词（未打卡的部分）
        val goal = DataStore.dailyGoal
        val done = DataStore.todayDone()
        val remain = (goal - done).coerceAtLeast(1)
        todayWords = DataStore.allWords().toMutableList().apply { shuffle(Random(System.currentTimeMillis())) }.take(remain)
        show()
    }

    private fun show() {
        if (todayWords.isEmpty()) return
        val w = todayWords[idx]
        wordText.text = w.w
        phText.text = w.ph
        meanText.text = "释义：${w.mean}"
        val ext = w.senses.filter { DataStore.obstacleWords().any { ow -> ow.w == w.w } }
        sensesText.text = if (ext.isNotEmpty()) "熟词生义：${ext.first().s}" else ""
        progressText.text = "第 ${idx + 1} / ${todayWords.size} 词"
    }

    override fun onBackPressed() { UIKit.confirmBack(this) }
}
