package com.daye.imageexplore

import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.widget.ImageView
import java.io.BufferedInputStream
import java.net.HttpURLConnection
import java.net.URL
import java.util.Collections
import java.util.concurrent.ConcurrentHashMap

/** 简易缩略图加载器：只活着当前进程，不开后台服务，窗口关掉就没有了。 */
object ImageLoader {
    private const val MAX = 120
    private val cache = Collections.synchronizedMap(object : LinkedHashMap<String, Bitmap>(MAX, 1f, true) {
        override fun removeEldestEntry(eldest: MutableMap.MutableEntry<String, Bitmap>?): Boolean = size > MAX
    })
    private val loading = ConcurrentHashMap<String, Boolean>()

    fun load(url: String, view: ImageView, referer: String = "https://www.pixiv.net/") {
        if (url.isEmpty()) return
        val hit = cache[url]
        if (hit != null) { view.setImageBitmap(hit); return }
        view.setImageResource(android.R.color.darker_gray)
        if (loading.putIfAbsent(url, true) != null) return
        Thread {
            var bmp: Bitmap? = null
            var c: HttpURLConnection? = null
            try {
                c = URL(url).openConnection() as HttpURLConnection
                c.connectTimeout = 8000
                c.readTimeout = 10000
                c.setRequestProperty("User-Agent", "Mozilla/5.0 (Linux; Android 13) ImageExploreAndroid/1.0")
                c.setRequestProperty("Referer", referer)
                val ck = try { android.webkit.CookieManager.getInstance().getCookie(url) ?: "" } catch (e: Exception) { "" }
                if (ck.isNotEmpty()) c.setRequestProperty("Cookie", ck)
                if (c.responseCode == 200) {
                    BufferedInputStream(c.inputStream).use {
                        val opts = BitmapFactory.Options().apply { inSampleSize = 2 }
                        bmp = BitmapFactory.decodeStream(it, null, opts)
                    }
                }
            } catch (e: Exception) { } finally {
                c?.disconnect()
                loading.remove(url)
            }
            if (bmp != null) {
                cache[url] = bmp!!
                view.post {
                    if (view.isAttachedToWindow) view.setImageBitmap(bmp)
                }
            }
        }.start()
    }
}
