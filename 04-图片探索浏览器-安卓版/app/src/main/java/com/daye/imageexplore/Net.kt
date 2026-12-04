package com.daye.imageexplore

import android.webkit.CookieManager
import org.json.JSONArray
import org.json.JSONObject
import java.io.BufferedReader
import java.io.InputStream
import java.io.InputStreamReader
import java.io.OutputStream
import java.net.HttpURLConnection
import java.net.URL
import java.util.Locale

/**
 * 纯 JDK 网络层：WebView JS fetch 失败时的兜底，以及图片下载。
 * Cookie 从 WebView 的 CookieManager 同步，保持登录态。
 */
object Net {

    private const val UA = "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 " +
            "(KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36 ImageExploreAndroid/1.0"

    private fun cookies(url: String): String =
        try { CookieManager.getInstance().getCookie(url) ?: "" } catch (e: Exception) { "" }

    private fun open(url: String, referer: String): HttpURLConnection {
        val c = URL(url).openConnection() as HttpURLConnection
        c.connectTimeout = 12000
        c.readTimeout = 20000
        c.instanceFollowRedirects = true
        c.setRequestProperty("User-Agent", UA)
        c.setRequestProperty("Accept-Language", "zh-CN,zh;q=0.9,ja;q=0.8,en;q=0.7")
        if (referer.isNotEmpty()) c.setRequestProperty("Referer", referer)
        val ck = cookies(url)
        if (ck.isNotEmpty()) c.setRequestProperty("Cookie", ck)
        return c
    }

    private fun text(url: String, referer: String): String? {
        var c: HttpURLConnection? = null
        try {
            c = open(url, referer)
            c.setRequestProperty("Accept", "application/json, text/plain, */*")
            if (c.responseCode != 200) return null
            return c.inputStream.use { readAll(it) }
        } catch (e: Exception) {
            return null
        } finally {
            c?.disconnect()
        }
    }

    private fun readAll(input: InputStream): String =
        BufferedReader(InputStreamReader(input, Charsets.UTF_8)).useLines { it.joinToString("\n") }

    private fun ext(u: String): String {
        val q = u.split("#")[0].split("?")[0]
        val e = (q.split(".").lastOrNull() ?: "").lowercase(Locale.ROOT)
        return if (Regex("^[a-z0-9]{2,5}$").matches(e)) e else "jpg"
    }

    /** 用 ajax 取一个作品的原图；失败返回空列表。 */
    fun fetchArtwork(id: String): List<PixImage> {
        val referer = "https://www.pixiv.net/artworks/$id"
        val body = text("https://www.pixiv.net/ajax/illust/$id/pages", referer) ?: return emptyList()
        val meta = text("https://www.pixiv.net/ajax/illust/$id", referer)
        var mw = 0; var mh = 0
        try {
            if (meta != null) {
                val b = JSONObject(meta).optJSONObject("body")
                if (b != null) { mw = b.optInt("width"); mh = b.optInt("height") }
            }
        } catch (e: Exception) { }
        val out = ArrayList<PixImage>()
        try {
            val arr: JSONArray = JSONObject(body).optJSONArray("body") ?: return emptyList()
            val seen = HashSet<String>()
            for (i in 0 until arr.length()) {
                val p = arr.optJSONObject(i) ?: continue
                val urls = p.optJSONObject("urls") ?: continue
                val u = urls.optString("original").ifEmpty {
                    urls.optString("regular").ifEmpty { urls.optString("small") }
                }
                if (u.isEmpty() || !seen.add(u)) continue
                out.add(PixImage(
                    url = u,
                    w = p.optInt("width", mw),
                    h = p.optInt("height", mh),
                    ext = ext(u),
                    pageId = id,
                    referer = referer
                ))
            }
        } catch (e: Exception) { }
        return out
    }

    /** 下载一张图到输出流，返回字节数；失败抛异常由调用方处理。 */
    fun download(url: String, referer: String, out: OutputStream, onProgress: ((Int) -> Unit)? = null): Int {
        var c: HttpURLConnection? = null
        try {
            c = open(url, referer)
            c.setRequestProperty("Accept", "image/avif,image/webp,image/apng,image/*,*/*;q=0.8")
            if (c.responseCode != 200) throw java.io.IOException("HTTP ${c.responseCode}")
            c.inputStream.use { input ->
                val buf = ByteArray(16 * 1024)
                var total = 0
                while (true) {
                    val n = input.read(buf)
                    if (n <= 0) break
                    out.write(buf, 0, n)
                    total += n
                    if (total % (256 * 1024) < buf.size) onProgress?.invoke(total)
                }
                out.flush()
                return total
            }
        } finally {
            c?.disconnect()
        }
    }
}
