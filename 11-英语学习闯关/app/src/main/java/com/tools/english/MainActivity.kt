package com.tools.english

import android.app.Activity
import android.app.AlertDialog
import android.content.Intent
import android.graphics.Color
import android.graphics.Typeface
import android.os.Bundle
import android.view.Gravity
import android.view.ViewGroup
import android.widget.*
import kotlin.system.exitProcess

class MainActivity : Activity() {
    private val NAVY = Color.parseColor("#1A237E")
    private val BLUE = Color.parseColor("#3949AB")
    private val GREEN = Color.parseColor("#2E7D32")
    private val ORANGE = Color.parseColor("#EF6C00")
    private val PURPLE = Color.parseColor("#6A1B9A")
    private val GRAY = Color.parseColor("#546E7A")

    private lateinit var goalText: TextView
    private lateinit var statsText: TextView

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        DataStore.init(this)

        val scroll = ScrollView(this)
        val box =LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(UIKit.dp(this@MainActivity,24), UIKit.dp(this@MainActivity,20),
                UIKit.dp(this@MainActivity,24), UIKit.dp(this@MainActivity,20))
            gravity = Gravity.CENTER_HORIZONTAL
        }
        scroll.addView(box, ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT))
        setContentView(scroll)

        box.addView(UIKit.title(this, "英语学习闯关", 28f, NAVY), UIKit.lp(this, bottom = 6))
        box.addView(UIKit.title(this, "高考词汇 · 语法闯关", 15f, GRAY, false), UIKit.lp(this, bottom = 16))

        // 词库信息
        val info = TextView(this).apply {
            text = "词库：高考大纲 ${DataStore.allWords().size} 词（含新增+熟词生义）\n中英互译 · 全拼输入 · 系统键盘"
            textSize = 13f; setTextColor(BLUE); gravity = Gravity.CENTER
            setBackgroundColor(Color.parseColor("#E3F2FD"))
            setPadding(UIKit.dp(this@MainActivity,12), UIKit.dp(this@MainActivity,10),
                UIKit.dp(this@MainActivity,12), UIKit.dp(this@MainActivity,10))
        }
        box.addView(info, UIKit.lp(this, bottom = 14))

        // 每日目标设置（整行自适应，避免右侧按钮被裁切）
        val goalRow = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            setPadding(0, 0, 0, 0)
        }
        goalText = UIKit.label(this, "每日任务：${DataStore.dailyGoal} 词/天", 16f, NAVY)
        goalText.typeface = Typeface.DEFAULT_BOLD
        goalRow.addView(goalText, UIKit.lp(this, w = 0, h = ViewGroup.LayoutParams.WRAP_CONTENT).apply { weight = 1f })
        val changeBtn = Button(this).apply {
            text = "更改"
            textSize = 13f
            setBackgroundColor(BLUE)
            setTextColor(Color.WHITE)
            isAllCaps = false
            setPadding(UIKit.dp(this@MainActivity, 14), UIKit.dp(this@MainActivity, 6),
                UIKit.dp(this@MainActivity, 14), UIKit.dp(this@MainActivity, 6))
            minWidth = 0
            minimumWidth = 0
        }
        changeBtn.setOnClickListener { showGoalDialog() }
        goalRow.addView(changeBtn, UIKit.lp(this, left = 10, w = ViewGroup.LayoutParams.WRAP_CONTENT, h = UIKit.dp(this, 38)))
        box.addView(goalRow, UIKit.lp(this, bottom = 10))

        statsText = UIKit.label(this, buildStats(), 14f, GRAY)
        statsText.gravity = Gravity.CENTER
        box.addView(statsText, UIKit.lp(this, bottom = 18))

        // 四个入口
        data class Entry(val title:String, val sub:String, val color:Int, val action:()->Unit)
        val entries = listOf(
            Entry("每日打卡背单词", "自选10/15/20词 · 连打10天得小红花", GREEN) {
                startActivity(Intent(this@MainActivity, StudyActivity::class.java))
            },
            Entry("单词无限闯关", "每关5词 · 零点强制结算 · 挑战最高关", ORANGE) {
                startActivity(Intent(this@MainActivity, ChallengeActivity::class.java))
            },
            Entry("语法课堂", "知识点讲解 + 单选题 · 自由练习", PURPLE) {
                startActivity(Intent(this@MainActivity, GrammarActivity::class.java))
            },
            Entry("成绩查询", "打卡 / 小红花 / 最高关 / 正确率", BLUE) {
                startActivity(Intent(this@MainActivity, ScoreActivity::class.java))
            }
        )
        for (entry in entries) {
            val title=entry.title; val sub=entry.sub; val color=entry.color; val action=entry.action
            val card = LinearLayout(this).apply {
                orientation = LinearLayout.HORIZONTAL
                setBackgroundColor(Color.WHITE)
                setPadding(UIKit.dp(this@MainActivity,14), UIKit.dp(this@MainActivity,14),
                    UIKit.dp(this@MainActivity,14), UIKit.dp(this@MainActivity,14))
                elevation = 3f
            }
            val icon = TextView(this).apply {
                text = "★"; textSize = 26f; setTextColor(Color.WHITE); gravity = Gravity.CENTER
                setBackgroundColor(color); layoutParams = LinearLayout.LayoutParams(UIKit.dp(this@MainActivity,52), UIKit.dp(this@MainActivity,52))
            }
            card.addView(icon, LinearLayout.LayoutParams(UIKit.dp(this,52), UIKit.dp(this,52)))
            val tv = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; gravity = Gravity.LEFT }
            tv.addView(UIKit.label(this@MainActivity, title, 18f, color))
            tv.addView(UIKit.label(this@MainActivity, sub, 12f, GRAY))
            card.addView(tv, UIKit.lp(this, left = 14, w = 0, h = UIKit.dp(this, 56)).apply { weight = 1f })
            card.setOnClickListener { action() }
            box.addView(card, UIKit.lp(this, bottom = 12))
        }

        box.addView(UIKit.title(this, "设计者：散步的哈士奇", 13f, GRAY, false), UIKit.lp(this, top = 10, bottom = 4))
        box.addView(UIKit.title(this, "退出自动清空后台 · 不占资源", 11f, GRAY, false), UIKit.lp(this))
    }

    private fun buildStats(): String {
        val done = DataStore.todayDone(); val goal = DataStore.dailyGoal
        return "今日 ${done}/${goal} 词 · 连续打卡 ${DataStore.streak()} 天 · 小红花 ${DataStore.flowers()} 朵 · 最高 ${DataStore.bestLevel} 关"
    }

    private fun showGoalDialog() {
        val goals = arrayOf("10 词/天", "15 词/天", "20 词/天")
        AlertDialog.Builder(this).setTitle("设置每日任务")
            .setSingleChoiceItems(goals, goals.indexOfFirst { it.startsWith("${DataStore.dailyGoal}") }) { d, which ->
                DataStore.dailyGoal = intArrayOf(10,15,20)[which]
                goalText.text = "每日任务：${DataStore.dailyGoal} 词/天"
                d.dismiss()
            }.show()
    }

    override fun onResume() { super.onResume(); statsText.text = buildStats() }

    override fun onBackPressed() {
        AlertDialog.Builder(this).setTitle("退出游戏")
            .setMessage("确定退出英语学习闯关吗？将清空后台程序。")
            .setPositiveButton("确定退出") { _, _ ->
                finishAndRemoveTask()
            }
            .setNegativeButton("取消", null).show()
    }
}
