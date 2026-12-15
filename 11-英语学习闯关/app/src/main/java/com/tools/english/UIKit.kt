package com.tools.english

import android.app.Activity
import android.content.Context
import android.util.TypedValue
import android.view.Gravity
import android.view.ViewGroup
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView
import android.graphics.Color
import android.graphics.Typeface

/** 公共UI工具：dp 单位（避免高分屏裁字）、按钮、标题 */
object UIKit {
    fun dp(ctx: Context, v: Int): Int =
        TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, v.toFloat(), ctx.resources.displayMetrics).toInt()

    fun sp(ctx: Context, v: Float): Float = v

    fun button(ctx: Context, text: String, bg: Int, size: Float = 18f): Button = Button(ctx).apply {
        this.text = text
        textSize = size
        typeface = Typeface.DEFAULT_BOLD
        setTextColor(Color.WHITE)
        setBackgroundColor(bg)
        isAllCaps = false
        minHeight = dp(ctx, 52)
    }

    fun title(ctx: Context, text: String, size: Float, color: Int, bold: Boolean = true): TextView = TextView(ctx).apply {
        this.text = text
        textSize = size
        setTextColor(color)
        gravity = Gravity.CENTER
        if (bold) typeface = Typeface.DEFAULT_BOLD
    }

    fun label(ctx: Context, text: String, size: Float, color: Int): TextView = TextView(ctx).apply {
        this.text = text
        textSize = size
        setTextColor(color)
    }

    fun lp(ctx: Context, w: Int = ViewGroup.LayoutParams.MATCH_PARENT, h: Int = ViewGroup.LayoutParams.WRAP_CONTENT,
           top: Int = 0, bottom: Int = 0, left: Int = 0, right: Int = 0): LinearLayout.LayoutParams =
        LinearLayout.LayoutParams(w, h).apply { setMargins(left, top, right, bottom) }

    /** 返回主页确认弹窗，退出清后台 */
    fun confirmBack(activity: Activity) {
        android.app.AlertDialog.Builder(activity)
            .setTitle("返回主页")
            .setMessage("确定要放弃当前进度返回主页吗？")
            .setPositiveButton("确定") { _, _ ->
                activity.finish()
            }
            .setNegativeButton("继续学习", null)
            .show()
    }
}
