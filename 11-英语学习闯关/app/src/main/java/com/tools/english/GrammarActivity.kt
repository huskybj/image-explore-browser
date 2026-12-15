package com.tools.english

import android.app.Activity
import android.app.AlertDialog
import android.graphics.Color
import android.graphics.Typeface
import android.os.Bundle
import android.view.Gravity
import android.view.ViewGroup
import android.widget.*

/** 语法课堂：知识点讲解 + 单选题，非必打卡 */
class GrammarActivity : Activity() {
    private val NAVY = Color.parseColor("#1A237E")
    private val PURPLE = Color.parseColor("#6A1B9A")
    private val GREEN = Color.parseColor("#2E7D32")
    private val RED = Color.parseColor("#C62828")
    private val GRAY = Color.parseColor("#546E7A")

    private var topicIdx = 0
    private var qIdx = 0
    private lateinit var content: LinearLayout

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val scroll = ScrollView(this)
        content = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(UIKit.dp(this@GrammarActivity,20), UIKit.dp(this@GrammarActivity,16),
                UIKit.dp(this@GrammarActivity,20), UIKit.dp(this@GrammarActivity,16))
        }
        scroll.addView(content, ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT))
        setContentView(scroll)
        showTopic()
    }

    private fun showTopic() {
        content.removeAllViews()
        val topic = GrammarBank.topics[topicIdx]
        content.addView(UIKit.title(this, "语法课堂", 21f, NAVY))
        content.addView(UIKit.title(this, "非必打卡 · 自由学习", 13f, GRAY, false), UIKit.lp(this, bottom = 12))

        // 知识点标签行
        val tagRow = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER }
        for (i in GrammarBank.topics.indices) {
            val t = TextView(this).apply {
                text = GrammarBank.topics[i].title; textSize = 12f
                setTextColor(if (i == topicIdx) Color.WHITE else PURPLE)
                setBackgroundColor(if (i == topicIdx) PURPLE else Color.parseColor("#F3E5F5"))
                setPadding(UIKit.dp(this@GrammarActivity,8), UIKit.dp(this@GrammarActivity,6),
                    UIKit.dp(this@GrammarActivity,8), UIKit.dp(this@GrammarActivity,6))
            }
            val ti = i
            t.setOnClickListener { topicIdx = ti; qIdx = 0; showTopic() }
            tagRow.addView(t, UIKit.lp(this, right = 4))
        }
        val tagScroll = HorizontalScrollView(this); tagScroll.addView(tagRow)
        content.addView(tagScroll, UIKit.lp(this, bottom = 14))

        // 讲解卡
        val card = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundColor(Color.WHITE); elevation = 3f
            setPadding(UIKit.dp(this@GrammarActivity,14), UIKit.dp(this@GrammarActivity,14),
                UIKit.dp(this@GrammarActivity,14), UIKit.dp(this@GrammarActivity,14))
        }
        card.addView(UIKit.label(this, "【${topic.title}】", 19f, PURPLE).apply { gravity = Gravity.LEFT }, UIKit.lp(this, bottom = 10))
        for (p in topic.points) {
            val tv = UIKit.label(this, "• $p", 14f, Color.parseColor("#212121")).apply { gravity = Gravity.LEFT }
            card.addView(tv, UIKit.lp(this, bottom = 6))
        }
        content.addView(card, UIKit.lp(this, bottom = 16))

        // 单选题
        val q = topic.questions[qIdx]
        content.addView(UIKit.label(this, "练一练（第 ${qIdx+1}/${topic.questions.size} 题）", 16f, PURPLE), UIKit.lp(this, bottom = 8))
        val qCard = TextView(this).apply {
            text = q.q; textSize = 17f; setTextColor(Color.parseColor("#212121"))
            setBackgroundColor(Color.WHITE); elevation = 2f
            setPadding(UIKit.dp(this@GrammarActivity,12), UIKit.dp(this@GrammarActivity,14),
                UIKit.dp(this@GrammarActivity,12), UIKit.dp(this@GrammarActivity,14))
        }
        content.addView(qCard, UIKit.lp(this, bottom = 10))

        val optCard = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundColor(Color.WHITE); elevation = 2f
            setPadding(UIKit.dp(this@GrammarActivity,12), UIKit.dp(this@GrammarActivity,8),
                UIKit.dp(this@GrammarActivity,12), UIKit.dp(this@GrammarActivity,8))
        }
        q.opts.forEachIndexed { oi, opt ->
            val b = Button(this).apply {
                text = opt; textSize = 15f; isAllCaps = false
                setBackgroundColor(Color.parseColor("#F5F5F5")); setTextColor(Color.parseColor("#212121"))
                gravity = Gravity.LEFT
            }
            b.setOnClickListener {
                val correct = oi == q.answer
                DataStore.addGrammar(correct)
                b.setBackgroundColor(if (correct) GREEN else RED)
                b.setTextColor(Color.WHITE)
                optCard.alpha = 0.6f
                val msg = if (correct) "✓ 正确！\n\n${q.explain}" else "✗ 错误，正确答案：${q.opts[q.answer]}\n\n${q.explain}"
                AlertDialog.Builder(this).setTitle(if (correct) "答对了" else "答错了")
                    .setMessage(msg)
                    .setPositiveButton(if (qIdx < topic.questions.size - 1) "下一题" else "返回主页") { _: android.content.DialogInterface, _: Int ->
                        if (qIdx < topic.questions.size - 1) { qIdx++; showTopic() } else finish()
                    }
                    .setCancelable(false).show()
            }
            optCard.addView(b, UIKit.lp(this, top = 4, bottom = 4))
        }
        content.addView(optCard)

        content.addView(UIKit.title(this, "语法正确率 ${DataStore.grammarRate()}%（${DataStore.grammarCorrect()}/${DataStore.grammarTotal()}）",
            13f, GRAY, false), UIKit.lp(this, top = 14))
    }

    override fun onBackPressed() { finish() }
}
