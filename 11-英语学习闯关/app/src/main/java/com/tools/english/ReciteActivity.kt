package com.tools.english

import android.app.Activity
import android.app.AlertDialog
import android.content.Context
import android.graphics.Color
import android.os.Bundle
import android.view.Gravity
import android.view.View
import android.view.inputmethod.InputMethodManager
import android.widget.*

/** 背诵测试：看中文输英文（系统键盘），逐词明确对错 */
class ReciteActivity : Activity() {
    private val NAVY = Color.parseColor("#1A237E")
    private val GREEN = Color.parseColor("#2E7D32")
    private val RED = Color.parseColor("#C62828")
    private val BLUE = Color.parseColor("#3949AB")
    private val GRAY = Color.parseColor("#546E7A")
    private val ORANGE = Color.parseColor("#EF6C00")

    private lateinit var progressText: TextView
    private lateinit var hintText: TextView
    private lateinit var input: EditText
    private lateinit var resultText: TextView
    private lateinit var submitBtn: Button
    private var words: List<String> = emptyList()
    private var idx = 0
    private var correctCount = 0

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        words = intent.getStringArrayExtra("words")?.toList()?.filter { it.isNotBlank() } ?: emptyList()

        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(UIKit.dp(this@ReciteActivity,20), UIKit.dp(this@ReciteActivity,16),
                UIKit.dp(this@ReciteActivity,20), UIKit.dp(this@ReciteActivity,16))
        }
        setContentView(root)

        root.addView(UIKit.title(this, "每日打卡 · 背诵", 21f, NAVY))
        progressText = UIKit.title(this, "", 16f, GREEN, false)
        root.addView(progressText, UIKit.lp(this, top = 4, bottom = 16))

        root.addView(UIKit.title(this, "看中文，输入完整英文单词", 14f, GRAY, false), UIKit.lp(this, bottom = 10))

        // 中文提示卡
        val hintCard = TextView(this).apply {
            textSize = 24f; setTextColor(Color.parseColor("#212121")); gravity = Gravity.CENTER
            typeface = android.graphics.Typeface.DEFAULT_BOLD
            setBackgroundColor(Color.parseColor("#FFF8E1"))
            setPadding(UIKit.dp(this@ReciteActivity,12), UIKit.dp(this@ReciteActivity,28),
                UIKit.dp(this@ReciteActivity,12), UIKit.dp(this@ReciteActivity,28))
        }
        hintText = hintCard
        root.addView(hintCard, UIKit.lp(this, bottom = 16))

        input = EditText(this).apply {
            textSize = 20f; hint = "输入英文答案..."
            isSingleLine = true; gravity = Gravity.CENTER
            setBackgroundColor(Color.WHITE)
            setPadding(UIKit.dp(this@ReciteActivity,12), UIKit.dp(this@ReciteActivity,14),
                UIKit.dp(this@ReciteActivity,12), UIKit.dp(this@ReciteActivity,14))
        }
        root.addView(input, UIKit.lp(this, bottom = 12))

        submitBtn = UIKit.button(this, "提交答案", BLUE, 19f)
        submitBtn.setOnClickListener { onSubmit() }
        root.addView(submitBtn)

        resultText = UIKit.title(this, "", 17f, GREEN, false)
        resultText.gravity = Gravity.LEFT
        root.addView(resultText, UIKit.lp(this, top = 16, h = UIKit.dp(this, 50)))

        root.addView(UIKit.title(this, "提示：拼写错误也算错，忽略大小写和首尾空格", 12f, GRAY, false),
            UIKit.lp(this, top = 10))

        show()
        // 弹出系统键盘
        input.postDelayed({
            input.requestFocus()
            (getSystemService(Context.INPUT_METHOD_SERVICE) as InputMethodManager)
                .showSoftInput(input, InputMethodManager.SHOW_IMPLICIT)
        }, 300)
    }

    private fun show() {
        if (words.isEmpty()) return
        val w = DataStore.allWords().find { it.w == words[idx] }
        // 显示中文释义（优先取第一个义项）
        val mean = w?.mean?.replace(Regex("^[a-z]+\\."), "")?.trim() ?: words[idx]
        hintText.text = mean
        progressText.text = "背诵测试 ${idx + 1} / ${words.size}"
        resultText.text = ""
        input.text.clear()
    }

    private fun onSubmit() {
        val ans = input.text.toString()
        if (ans.isBlank()) {
            resultText.text = "请先输入答案"
            resultText.setTextColor(ORANGE)
            return
        }
        val target = words[idx]
        if (DataStore.judge(target, ans)) {
            correctCount++
            resultText.text = "✓ 正确！$target"
            resultText.setTextColor(GREEN)
        } else {
            resultText.text = "✗ 错误，正确答案是：$target"
            resultText.setTextColor(RED)
        }
        submitBtn.text = if (idx == words.size - 1) "完成打卡" else "下一题 →"
        submitBtn.setOnClickListener { next() }
        hideKeyboard()
    }

    private fun next() {
        if (idx < words.size - 1) {
            idx++
            submitBtn.text = "提交答案"
            submitBtn.setOnClickListener { onSubmit() }
            show()
        } else {
            finishDay()
        }
    }

    private fun finishDay() {
        DataStore.addTodayDone(words.size)
        if (DataStore.todayDone() >= DataStore.dailyGoal && !DataStore.todayChecked()) {
            DataStore.markTodayChecked()
        }
        AlertDialog.Builder(this).setTitle("打卡完成")
            .setMessage("今日背诵完成！答对 $correctCount / ${words.size} 词。\n连续打卡 ${DataStore.streak()} 天，小红花 ${DataStore.flowers()} 朵。")
            .setPositiveButton("返回主页") { _, _ -> finish() }
            .setCancelable(false).show()
    }

    private fun hideKeyboard() {
        (getSystemService(Context.INPUT_METHOD_SERVICE) as InputMethodManager)
            .hideSoftInputFromWindow(input.windowToken, 0)
    }

    override fun onBackPressed() { UIKit.confirmBack(this) }
}
