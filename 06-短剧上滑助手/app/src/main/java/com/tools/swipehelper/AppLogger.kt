package com.tools.swipehelper

import android.content.Context
import java.io.File
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

/**
 * 本机运行日志器（v1.4 新增）。
 *
 * 目的：记录"为什么这一集没自动上滑 / 为什么上滑了"，方便用户反馈问题时定位。
 * 只写本机文件，不联网、不上传、不读取任何与关键词匹配无关的界面内容。
 * 日志落在应用外部私有目录：/sdcard/Android/data/com.tools.swipehelper/files/run_log.txt
 * 超过上限自动截断只保留最近部分，避免无限增长。
 */
object AppLogger {
    private const val LOG_FILE = "run_log.txt"
    private const val MAX_BYTES = 240 * 1024          // 约 240KB 上限
    private val fmt = SimpleDateFormat("MM-dd HH:mm:ss", Locale.getDefault())

    private fun logFile(ctx: Context): File {
        val dir = ctx.getExternalFilesDir(null) ?: ctx.filesDir
        return File(dir, LOG_FILE)
    }

    /** 追加一行日志，任何异常都被吞掉，绝不影响主功能 */
    fun log(ctx: Context, msg: String) {
        try {
            val f = logFile(ctx)
            val line = "${fmt.format(Date())}  $msg\n"
            if (f.exists() && f.length() + line.toByteArray().size > MAX_BYTES) {
                val text = f.readText()
                val keep = text.takeLast(MAX_BYTES / 2)
                f.writeText(keep)
            }
            f.appendText(line)
        } catch (_: Exception) {
        }
    }

    /** 读取最近日志（最多返回末尾 8000 字符），用于界面展示 */
    fun read(ctx: Context): String = try {
        val f = logFile(ctx)
        if (!f.exists()) "（暂无日志，使用一会儿后这里会有记录）"
        else f.readText().takeLast(8000)
    } catch (e: Exception) {
        "（读取日志失败：${e.message}）"
    }

    /** 清空日志 */
    fun clear(ctx: Context) {
        try { logFile(ctx).writeText("") } catch (_: Exception) {}
    }

    /** 日志文件路径，供说明里告知用户 */
    fun path(ctx: Context): String = logFile(ctx).absolutePath
}
