package com.tools.english

import android.content.Context
import android.content.SharedPreferences
import org.json.JSONArray
import org.json.JSONObject
import java.io.BufferedReader
import java.io.InputStreamReader
import java.text.SimpleDateFormat
import java.util.Calendar
import java.util.Locale

data class Word(val w: String, val ph: String, val mean: String, val cat: Int, val senses: List<Sense> = emptyList())
data class Sense(val s: String, val t: String)

/** 词库 + 学习数据持久化 */
object DataStore {
    private var words: List<Word> = emptyList()
    private var prefs: SharedPreferences? = null

    fun init(ctx: Context) {
        if (words.isEmpty()) {
            words = loadWords(ctx)
        }
        if (prefs == null) prefs = ctx.getSharedPreferences("english_game", Context.MODE_PRIVATE)
    }

    private fun loadWords(ctx: Context): List<Word> {
        val out = mutableListOf<Word>()
        try {
            val names = ctx.assets.list("") ?: emptyArray()
            // 读 senses.json -> word -> List<Sense>
            val senseMap = mutableMapOf<String, MutableList<Sense>>()
            val sText = ctx.assets.open("senses.json").bufferedReader().use { it.readText() }
            val sObj = JSONObject(sText)
            val sKeys = sObj.keys()
            while (sKeys.hasNext()) {
                val k = sKeys.next()
                val arr = sObj.getJSONArray(k)
                val list = mutableListOf<Sense>()
                for (i in 0 until arr.length()) {
                    val o = arr.getJSONObject(i)
                    list.add(Sense(o.getString("s"), o.optString("t", "")))
                }
                senseMap[k] = list
            }
            // 读 wordbank.json
            val wText = ctx.assets.open("wordbank.json").bufferedReader().use { it.readText() }
            val arr = JSONArray(wText)
            for (i in 0 until arr.length()) {
                val o = arr.getJSONObject(i)
                val w = o.getString("w")
                val senses = senseMap[w]?.toList() ?: emptyList()
                out.add(Word(w, o.optString("ph", ""), o.optString("mean", ""), o.optInt("cat", 0), senses))
            }
        } catch (e: Exception) {
            e.printStackTrace()
        }
        return out
    }

    fun allWords(): List<Word> = words
    fun wordCount(): Int = words.size

    /** 有熟词生义的词（障碍词模式用）：只取生义与常见义明显不同的 */
    fun obstacleWords(): List<Word> = words.filter { w ->
        w.senses.any { s -> isTrueSecondSense(w.mean, s.s) }
    }

    private fun isTrueSecondSense(common: String, second: String): Boolean {
        // 生义与常见义核心字不同才算真生义（去掉词性标记后比较）
        val c = common.replace(Regex("^[a-z]+\\."), "").replace(Regex("[（(].*[）)]"), "").trim()
        val s = second.replace(Regex("^[a-z]+\\."), "").trim()
        if (s.length < 2) return false
        // 生义的前2字不在常见义里，视为真生义
        val head = s.take(2)
        return !c.contains(head)
    }

    // ---------- 每日打卡 ----------
    private fun today(): String = SimpleDateFormat("yyyy-MM-dd", Locale.getDefault()).format(Calendar.getInstance().time)

    var dailyGoal: Int
        get() = prefs!!.getInt("daily_goal", 10)
        set(v) = prefs!!.edit().putInt("daily_goal", v).apply()

    fun todayDone(): Int = prefs!!.getInt("done_${today()}", 0)
    fun addTodayDone(n: Int) = prefs!!.edit().putInt("done_${today()}", todayDone() + n).apply()
    fun todayChecked(): Boolean = prefs!!.getBoolean("check_${today()}", false)
    fun markTodayChecked() = prefs!!.edit().putBoolean("check_${today()}", true).apply()

    /** 连续打卡天数（从今天或昨天往回数） */
    fun streak(): Int {
        val cal = Calendar.getInstance()
        // 今天没打卡则从昨天开始数
        if (!todayChecked()) cal.add(Calendar.DATE, -1)
        var count = 0
        while (true) {
            val d = SimpleDateFormat("yyyy-MM-dd", Locale.getDefault()).format(cal.time)
            if (prefs!!.getBoolean("check_$d", false)) { count++; cal.add(Calendar.DATE, -1) }
            else break
        }
        return count
    }

    /** 小红花 = 连续打卡天数 / 10 */
    fun flowers(): Int = streak() / 10

    /** 最近N天是否打卡（供日历显示） */
    fun checkedOn(offsetFromToday: Int): Boolean {
        val cal = Calendar.getInstance()
        cal.add(Calendar.DATE, -offsetFromToday)
        val d = SimpleDateFormat("yyyy-MM-dd", Locale.getDefault()).format(cal.time)
        return prefs!!.getBoolean("check_$d", false)
    }

    // ---------- 无限闯关 ----------
    var bestLevel: Int
        get() = prefs!!.getInt("best_level", 0)
        set(v) { if (v > bestLevel) prefs!!.edit().putInt("best_level", v).apply() }

    /** 当天闯关数（零点强制结算：用日期做key，跨天自动归零） */
    fun todayLevel(): Int = prefs!!.getInt("level_${today()}", 0)
    fun setTodayLevel(v: Int) = prefs!!.edit().putInt("level_${today()}", v).apply()

    /** 已结算的历史关卡记录：(日期,关数) 列表 */
    fun levelHistory(): List<Pair<String, Int>> {
        val out = mutableListOf<Pair<String, Int>>()
        prefs!!.all.forEach { (k, v) ->
            if (k.startsWith("level_") && v is Int && v > 0) out.add(k.removePrefix("level_") to v)
        }
        return out.sortedByDescending { it.first }
    }

    // ---------- 语法成绩 ----------
    fun grammarCorrect(): Int = prefs!!.getInt("grammar_correct", 0)
    fun grammarTotal(): Int = prefs!!.getInt("grammar_total", 0)
    fun addGrammar(correct: Boolean) {
        val e = prefs!!.edit()
        e.putInt("grammar_total", grammarTotal() + 1)
        if (correct) e.putInt("grammar_correct", grammarCorrect() + 1)
        e.apply()
    }
    fun grammarRate(): Int = if (grammarTotal() == 0) 0 else grammarCorrect() * 100 / grammarTotal()

    /** 判题：忽略大小写和首尾空格，完全一致才算对 */
    fun judge(word: String, input: String): Boolean =
        input.trim().lowercase(Locale.getDefault()) == word.trim().lowercase(Locale.getDefault())
}
