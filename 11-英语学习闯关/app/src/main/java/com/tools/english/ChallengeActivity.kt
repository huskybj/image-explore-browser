package com.tools.english

import android.app.Activity
import android.app.AlertDialog
import android.content.Context
import android.graphics.Color
import android.graphics.Typeface
import android.graphics.drawable.ShapeDrawable
import android.graphics.drawable.shapes.OvalShape
import android.os.Bundle
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.view.inputmethod.InputMethodManager
import android.widget.*
import kotlin.random.Random

/** 无限闯关：每关5词，全对进下一关；错1个本关重来；每天24:00强制结算次日重开 */
class ChallengeActivity : Activity() {
    private val NAVY = Color.parseColor("#1A237E")
    private val GREEN = Color.parseColor("#2E7D32")
    private val RED = Color.parseColor("#C62828")
    private val BLUE = Color.parseColor("#3949AB")
    private val ORANGE = Color.parseColor("#EF6C00")
    private val GRAY = Color.parseColor("#546E7A")

    private lateinit var levelText: TextView
    private lateinit var progressText: TextView
    private lateinit var hintText: TextView
    private lateinit var input: EditText
    private lateinit var resultText: TextView
    private lateinit var dots: LinearLayout
    private lateinit var pauseLayer: FrameLayout
    private var level = 1
    private var qIdx = 0
    private var words = mutableListOf<String>()
    private var paused = false

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        // 今日关卡数用日期做key，跨天自动归零；进来从"今日已完成关数+1"开始
        level = DataStore.todayLevel() + 1

        val content = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(UIKit.dp(this@ChallengeActivity,20), UIKit.dp(this@ChallengeActivity,16),
                UIKit.dp(this@ChallengeActivity,20), UIKit.dp(this@ChallengeActivity,16))
        }
        val frame = FrameLayout(this)
        frame.addView(content, FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT))
        setContentView(frame)

        content.addView(UIKit.title(this, "单词无限闯关", 21f, NAVY))
        levelText = UIKit.title(this, "", 28f, ORANGE)
        content.addView(levelText, UIKit.lp(this, top = 6))
        progressText = UIKit.title(this, "", 13f, GRAY, false)
        content.addView(progressText, UIKit.lp(this, bottom = 12))

        val topRow = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
        val pauseBtn = UIKit.button(this, "暂停", GRAY, 15f)
        pauseBtn.setOnClickListener { pause() }
        val endBtn = UIKit.button(this, "结束结算", GRAY, 15f)
        endBtn.setOnClickListener { settle() }
        topRow.addView(pauseBtn, UIKit.lp(this, w = 0).apply { weight = 1f })
        topRow.addView(endBtn, UIKit.lp(this, w = 0, left = 8).apply { weight = 1f })
        content.addView(topRow, UIKit.lp(this, bottom = 16))

        hintText = TextView(this).apply {
            textSize = 23f; setTextColor(Color.parseColor("#212121")); gravity = Gravity.CENTER
            typeface = Typeface.DEFAULT_BOLD
            setBackgroundColor(Color.parseColor("#FFF8E1"))
            setPadding(UIKit.dp(this@ChallengeActivity,12), UIKit.dp(this@ChallengeActivity,26),
                UIKit.dp(this@ChallengeActivity,12), UIKit.dp(this@ChallengeActivity,26))
        }
        content.addView(hintText, UIKit.lp(this, bottom = 14))

        input = EditText(this).apply {
            textSize = 20f; hint = "输入英文答案..."; isSingleLine = true; gravity = Gravity.CENTER
            setPadding(UIKit.dp(this@ChallengeActivity,12), UIKit.dp(this@ChallengeActivity,14),
                UIKit.dp(this@ChallengeActivity,12), UIKit.dp(this@ChallengeActivity,14))
        }
        content.addView(input, UIKit.lp(this, bottom = 10))

        val submitBtn = UIKit.button(this, "提交答案", BLUE, 18f)
        submitBtn.setOnClickListener { onSubmit() }
        content.addView(submitBtn)

        resultText = UIKit.title(this, "", 16f, GREEN, false)
        resultText.gravity = Gravity.CENTER
        content.addView(resultText, UIKit.lp(this, top = 12, h = UIKit.dp(this, 44)))

        dots = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER }
        content.addView(dots, UIKit.lp(this, top = 8, bottom = 14))

        content.addView(UIKit.title(this, "每关 5 词 · 全对进下一关，错1个重来本关", 13f, GRAY, false), UIKit.lp(this, bottom = 6))
        content.addView(UIKit.title(this, "每天 24:00 强制结算当日闯关，次日重开", 13f, ORANGE, false))

        // 暂停遮罩：深色半透明层 + 文字，覆盖全屏（大爷要求暂停必须遮挡画面）
        pauseLayer = FrameLayout(this).apply {
            setBackgroundColor(Color.parseColor("#E6212121"))
            visibility = View.GONE
            val label = TextView(this@ChallengeActivity).apply {
                text = "已暂停\n\n点击屏幕继续\n\n画面已遮盖 · 计时停止"
                textSize = 24f; setTextColor(Color.WHITE); gravity = Gravity.CENTER
                typeface = Typeface.DEFAULT_BOLD; setLineSpacing(0f, 1.4f)
            }
            addView(label, FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT))
            setOnClickListener { resume() }
        }
        frame.addView(pauseLayer, FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT))

        newLevel()
    }

    private fun newLevel() {
        words = DataStore.allWords().toMutableList().apply { shuffle(Random(System.currentTimeMillis())) }
            .take(5).map { it.w }.toMutableList()
        qIdx = 0
        levelText.text = "第 $level 关"
        updateDots()
        show()
    }

    private fun show() {
        val w = DataStore.allWords().find { it.w == words[qIdx] }
        hintText.text = w?.mean?.replace(Regex("^[a-z]+\\."), "")?.trim() ?: words[qIdx]
        progressText.text = "本关第 ${qIdx + 1}/5 词 · 今日已闯 ${level - 1} 关"
        resultText.text = ""
        input.text.clear()
    }

    private fun updateDots() {
        dots.removeAllViews()
        for (i in 0 until 5) {
            val v = View(this).apply {
                background = ShapeDrawable(OvalShape()).apply { paint.color = if (i < qIdx) GREEN else Color.parseColor("#CFD8DC") }
            }
            dots.addView(v, LinearLayout.LayoutParams(UIKit.dp(this,14), UIKit.dp(this,14)).apply {
                setMargins(UIKit.dp(this@ChallengeActivity,5), 0, UIKit.dp(this@ChallengeActivity,5), 0)
            })
        }
    }

    private fun onSubmit() {
        val ans = input.text.toString()
        if (ans.isBlank()) { resultText.text = "请先输入答案"; resultText.setTextColor(ORANGE); return }
        if (DataStore.judge(words[qIdx], ans)) {
            resultText.text = "✓ 正确！${words[qIdx]}"; resultText.setTextColor(GREEN)
            qIdx++
            if (qIdx >= 5) {
                DataStore.setTodayLevel(level)
                DataStore.bestLevel = level
                AlertDialog.Builder(this).setTitle("通关！")
                    .setMessage("第 $level 关全部答对！\n今日已闯 $level 关 · 历史最高 ${DataStore.bestLevel} 关")
                    .setPositiveButton("下一关") { _, _ -> level++; newLevel() }
                    .setCancelable(false).show()
                return
            }
            updateDots()
            input.postDelayed({ show() }, 400)
        } else {
            val cleared = level - 1
            DataStore.setTodayLevel(cleared)
            resultText.text = "✗ 错误！正确答案 ${words[qIdx]}，本关重来"
            resultText.setTextColor(RED)
            AlertDialog.Builder(this).setTitle("闯关失败")
                .setMessage("答错了，第 $level 关重来。\n今日已闯 $cleared 关，历史最高 ${DataStore.bestLevel} 关。")
                .setPositiveButton("重来本关") { _, _ -> newLevel() }
                .setCancelable(false).show()
        }
    }

    private fun pause() { paused = true; pauseLayer.visibility = View.VISIBLE; hideKeyboard() }
    private fun resume() { paused = false; pauseLayer.visibility = View.GONE }

    private fun settle() {
        val cleared = level - 1
        DataStore.setTodayLevel(cleared)
        AlertDialog.Builder(this).setTitle("今日结算")
            .setMessage("今日共闯 $cleared 关。\n历史最高 ${DataStore.bestLevel} 关。\n每天 24:00 自动结算并重置，次日从新的一天开始。")
            .setPositiveButton("返回主页") { _, _ -> finish() }
            .setCancelable(false).show()
    }

    private fun hideKeyboard() {
        (getSystemService(Context.INPUT_METHOD_SERVICE) as InputMethodManager)
            .hideSoftInputFromWindow(input.windowToken, 0)
    }

    override fun onBackPressed() { if (paused) resume() else UIKit.confirmBack(this) }
}
