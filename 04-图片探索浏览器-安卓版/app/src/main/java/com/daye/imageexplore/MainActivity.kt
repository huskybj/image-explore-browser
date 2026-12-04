package com.daye.imageexplore

import android.annotation.SuppressLint
import android.app.Activity
import android.app.AlertDialog
import android.app.Dialog
import android.content.ContentValues
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.content.SharedPreferences
import android.graphics.Bitmap
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.Environment
import android.provider.DocumentsContract
import android.provider.MediaStore
import android.text.TextUtils
import android.view.View
import android.view.ViewGroup
import android.webkit.CookieManager
import android.webkit.JavascriptInterface
import android.webkit.WebChromeClient
import android.webkit.WebSettings
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.AdapterView
import android.widget.BaseAdapter
import android.widget.Button
import android.widget.CheckBox
import android.widget.EditText
import android.widget.ImageView
import android.widget.ListView
import android.widget.Spinner
import android.widget.TextView
import android.widget.Toast
import org.json.JSONArray
import org.json.JSONObject
import java.io.ByteArrayOutputStream
import java.io.File
import java.io.FileOutputStream
import java.util.Locale

class MainActivity : Activity() {

    private lateinit var web: WebView
    private lateinit var urlEdit: EditText
    private lateinit var statusText: TextView
    private lateinit var zoomText: TextView

    private lateinit var prefs: SharedPreferences
    private var fmt = "全部"
    private var minW = 0
    private var minH = 0
    private var minKb = 0
    private var dirUri = ""

    private var artworks = ArrayList<Artwork>()
    private var images = ArrayList<PixImage>()
    private var busy = false
    private var cancel = false
    private var zoom = 100
    private val zoomSteps = intArrayOf(10, 25, 50, 75, 100, 125, 150, 200, 300, 500)

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_main)
        prefs = getSharedPreferences("image_explore", Context.MODE_PRIVATE)
        loadPrefs()

        web = findViewById(R.id.webView)
        urlEdit = findViewById(R.id.urlEdit)
        statusText = findViewById(R.id.statusText)
        zoomText = findViewById(R.id.zoomText)

        val s: WebSettings = web.settings
        s.javaScriptEnabled = true
        s.domStorageEnabled = true
        s.databaseEnabled = true
        s.setSupportZoom(true)
        s.builtInZoomControls = true
        s.displayZoomControls = false
        s.cacheMode = WebSettings.LOAD_DEFAULT
        s.userAgentString = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 " +
                "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 ImageExploreAndroid/1.0"
        web.addJavascriptInterface(JsBridge(), "Android")
        web.webViewClient = object : WebViewClient() {
            override fun onPageFinished(view: WebView?, url: String?) {
                if (!url.isNullOrEmpty() && !url.startsWith("about:")) {
                    urlEdit.setText(url)
                    zoom = 100
                    zoomText.text = "100%"
                    status("页面已打开，可点“探索网址”")
                }
            }
        }
        web.webChromeClient = object : WebChromeClient() { }

        findViewById<Button>(R.id.goBtn).setOnClickListener { goUrl() }
        urlEdit.setOnEditorActionListener { _, _, _ -> goUrl(); true }
        findViewById<Button>(R.id.btnExploreUrls).setOnClickListener { exploreUrls() }
        findViewById<Button>(R.id.btnExploreImages).setOnClickListener { exploreImagesFromSelection() }
        findViewById<Button>(R.id.btnDownload).setOnClickListener { downloadFromSelection() }
        findViewById<Button>(R.id.btnStop).setOnClickListener {
            cancel = true
            status("已发出停止指令")
        }
        findViewById<Button>(R.id.btnZoomIn).setOnClickListener { stepZoom(1) }
        findViewById<Button>(R.id.btnZoomOut).setOnClickListener { stepZoom(-1) }
        findViewById<Button>(R.id.btnSettings).setOnClickListener { showSettings() }

        if (Build.VERSION.SDK_INT <= 28 &&
            checkSelfPermission(android.Manifest.permission.WRITE_EXTERNAL_STORAGE) !=
            PackageManager.PERMISSION_GRANTED) {
            requestPermissions(arrayOf(android.Manifest.permission.WRITE_EXTERNAL_STORAGE), 7)
        }

        val last = prefs.getString("last_url", "") ?: ""
        web.loadUrl(if (last.isNotEmpty()) last else "https://www.pixiv.net/")
    }

    private fun loadPrefs() {
        fmt = prefs.getString("fmt", "全部") ?: "全部"
        minW = prefs.getInt("min_w", 0)
        minH = prefs.getInt("min_h", 0)
        minKb = prefs.getInt("min_kb", 0)
        dirUri = prefs.getString("dir_uri", "") ?: ""
    }

    private fun status(msg: String) {
        runOnUiThread { statusText.text = msg }
    }

    private fun toast(msg: String) {
        runOnUiThread { Toast.makeText(this, msg, Toast.LENGTH_SHORT).show() }
    }

    private fun goUrl() {
        var u = urlEdit.text.toString().trim()
        if (u.isEmpty()) { toast("请先输入网址"); return }
        if (!u.contains("://")) u = "https://$u"
        web.loadUrl(u)
        status("正在打开 $u")
    }

    private fun stepZoom(dir: Int) {
        var idx = zoomSteps.indexOf(zoom)
        if (idx < 0) idx = zoomSteps.indexOf(100)
        idx = (idx + dir).coerceIn(0, zoomSteps.size - 1)
        val target = zoomSteps[idx]
        val factor = target.toFloat() / zoom.toFloat()
        try { web.zoomBy(factor) } catch (e: Exception) { }
        zoom = target
        zoomText.text = "$zoom%"
    }

    // ---------------- JS 回传 ----------------

    private inner class JsBridge {
        @JavascriptInterface
        fun urlExploreResult(json: String) {
            runOnUiThread {
                try {
                    val o = JSONObject(json)
                    val arr = o.optJSONArray("urls") ?: JSONArray()
                    val seen = HashSet<String>()
                    val list = ArrayList<Artwork>()
                    for (i in 0 until arr.length()) {
                        val a = arr.optJSONObject(i) ?: continue
                        val url = a.optString("u")
                        val id = a.optString("id")
                        if (url.isEmpty() || id.isEmpty() || !seen.add(id)) continue
                        list.add(Artwork(
                            id = id,
                            url = url,
                            thumb = a.optString("thumb"),
                            count = a.optInt("count")
                        ))
                    }
                    artworks = list
                    status("探索到 ${artworks.size} 个作品页")
                    if (artworks.isEmpty()) {
                        toast("本页未发现作品页网址，请先打开画师主页/收藏页/搜索页")
                    } else {
                        showArtworkDialog()
                    }
                } catch (e: Exception) {
                    status("解析探索结果失败：${e.message}")
                }
            }
        }

        @JavascriptInterface
        fun pixivPagesResult(json: String) {
            // 由后台线程等待的 CountDownLatch 使用；此处只记录原始串
            synchronized(jsResult) { jsResult[0] = json }
        }

        @JavascriptInterface
        fun log(msg: String) {
            android.util.Log.d("ImageExplore", msg)
        }
    }

    private val jsResult = arrayOf("")

    // ---------------- 第一步：探索网址 ----------------

    private fun exploreUrls() {
        if (busy) { toast("正在执行其它任务，请先点“停止”"); return }
        status("正在探索本页作品网址…")
        try { web.evaluateJavascript(Js.URL_EXPLORE_JS, null) }
        catch (e: Exception) { status("探索脚本失败：${e.message}") }
    }

    private fun showArtworkDialog() {
        val dlg = Dialog(this)
        dlg.setTitle("探索到的作品页（共 ${artworks.size} 个）")
        dlg.setContentView(R.layout.dialog_artworks)
        val lv = dlg.findViewById<ListView>(R.id.artList)
        dlg.findViewById<TextView>(R.id.artTitle).text =
            "勾选要抓图的作品页（共 ${artworks.size} 个）"
        val adapter = object : BaseAdapter() {
            override fun getCount() = artworks.size
            override fun getItem(i: Int): Artwork = artworks[i]
            override fun getItemId(i: Int) = i.toLong()
            override fun getView(i: Int, convertView: View?, parent: ViewGroup?): View {
                val v = convertView ?: layoutInflater.inflate(R.layout.item_artwork, parent, false)
                val item = artworks[i]
                val chk = v.findViewById<CheckBox>(R.id.artCheck)
                chk.isChecked = item.checked
                chk.isClickable = false
                v.findViewById<TextView>(R.id.artUrl).text = item.url
                v.findViewById<TextView>(R.id.artCount).text =
                    if (item.count > 0) "主图 ${item.count} 张" else "主图数量未知"
                ImageLoader.load(item.thumb, v.findViewById(R.id.artThumb))
                v.setOnClickListener { item.checked = !item.checked; chk.isChecked = item.checked }
                return v
            }
        }
        lv.adapter = adapter
        dlg.findViewById<Button>(R.id.artAll).setOnClickListener {
            artworks.forEach { it.checked = true }; adapter.notifyDataSetChanged()
        }
        dlg.findViewById<Button>(R.id.artNone).setOnClickListener {
            artworks.forEach { it.checked = false }; adapter.notifyDataSetChanged()
        }
        dlg.findViewById<Button>(R.id.artClose).setOnClickListener { dlg.dismiss() }
        dlg.findViewById<Button>(R.id.artNext).setOnClickListener {
            val picked = artworks.filter { it.checked }
            if (picked.isEmpty()) { toast("至少选一个作品页"); return@setOnClickListener }
            dlg.dismiss()
            exploreImages(picked)
        }
        dlg.show()
    }

    // ---------------- 第二步：逐页取原图 ----------------

    private fun exploreImagesFromSelection() {
        if (artworks.isEmpty()) {
            toast("请先点“探索网址”")
            return
        }
        showArtworkDialog()
    }

    private fun exploreImages(picked: List<Artwork>) {
        if (busy) { toast("正在执行其它任务，请先点“停止”"); return }
        busy = true
        cancel = false
        status("正在抓取 ${picked.size} 个作品页的原图…")
        Thread {
            val found = ArrayList<PixImage>()
            val failedIds = ArrayList(picked.map { it.id })

            // 主路径：在 WebView 当前域内用站内 ajax（同域自动带 cookie）
            try {
                val ids = JSONArray()
                picked.forEach { ids.put(it.id) }
                val idsJson = ids.toString()
                synchronized(jsResult) { jsResult[0] = "" }
                runOnUiThread {
                    try {
                        web.evaluateJavascript("window.__SB_IDS__=$idsJson;", null)
                        web.evaluateJavascript(Js.PIXIV_API_JS, null)
                    } catch (e: Exception) { }
                }
                // 脚本本身是异步 fetch：等 JS 回传结果，不是等脚本同步执行结束
                val deadline = System.currentTimeMillis() + 25000
                while (System.currentTimeMillis() < deadline && !cancel) {
                    val got = synchronized(jsResult) { jsResult[0] }
                    if (got.isNotEmpty()) break
                    Thread.sleep(200)
                }
                val raw = synchronized(jsResult) { jsResult[0] }
                if (raw.isNotEmpty()) {
                    var s = raw.trim()
                    if (s.startsWith("\"")) {
                        s = JSONObject("{\"v\":$s}").getString("v")
                    }
                    val res = JSONObject(s).optJSONArray("results") ?: JSONArray()
                    for (i in 0 until res.length()) {
                        if (cancel) break
                        val r = res.optJSONObject(i) ?: continue
                        val id = r.optString("id")
                        val arr = r.optJSONArray("images") ?: JSONArray()
                        for (j in 0 until arr.length()) {
                            val im = arr.optJSONObject(j) ?: continue
                            val u = im.optString("u")
                            if (u.isEmpty()) continue
                            found.add(PixImage(
                                url = u,
                                w = im.optInt("w"),
                                h = im.optInt("h"),
                                ext = im.optString("e").ifEmpty { "jpg" },
                                pageId = id,
                                referer = "https://www.pixiv.net/artworks/$id"
                            ))
                        }
                        if (arr.length() > 0) failedIds.remove(id)
                    }
                }
            } catch (e: Exception) {
                android.util.Log.d("ImageExplore", "js fetch failed: ${e.message}")
            }

            // 兜底：JS 失败/超时/非 pixiv 域，用网络层带 WebView cookie 直接取
            for (id in failedIds) {
                if (cancel) break
                try {
                    val got = Net.fetchArtwork(id)
                    found.addAll(got)
                    status("已抓 $id：${got.size} 张")
                } catch (e: Exception) { }
            }

            // 按规则预选（尺寸未知不自动勾选，与原版一致）
            found.forEach { it.checked = passRule(it) }
            images = found
            busy = false
            runOnUiThread {
                status("共抓到 ${images.size} 张图，请勾选后下载")
                if (images.isEmpty()) {
                    toast("没抓到作品原图，请确认已登录 Pixiv 且页面可访问")
                } else {
                    showImageDialog()
                }
            }
        }.start()
    }

    private fun passRule(im: PixImage): Boolean {
        if (im.w <= 0 || im.h <= 0) return false
        if (fmt != "全部" && !im.ext.equals(fmt, ignoreCase = true)) return false
        if (im.w < minW || im.h < minH) return false
        return true
    }

    // ---------------- 第三步：勾选下载 ----------------

    private fun downloadFromSelection() {
        if (images.isEmpty()) { toast("请先点“探索图片”"); return }
        showImageDialog()
    }

    private fun showImageDialog() {
        val dlg = Dialog(this)
        dlg.setTitle("图片列表（共 ${images.size} 张）")
        dlg.setContentView(R.layout.dialog_images)
        val lv = dlg.findViewById<ListView>(R.id.imgList)
        dlg.findViewById<TextView>(R.id.imgTitle).text =
            "勾选要下载的图片（已按规则预选 ${images.count { it.checked }} 张）"
        val adapter = object : BaseAdapter() {
            override fun getCount() = images.size
            override fun getItem(i: Int): PixImage = images[i]
            override fun getItemId(i: Int) = i.toLong()
            override fun getView(i: Int, convertView: View?, parent: ViewGroup?): View {
                val v = convertView ?: layoutInflater.inflate(R.layout.item_image, parent, false)
                val item = images[i]
                val chk = v.findViewById<CheckBox>(R.id.imgCheck)
                chk.isChecked = item.checked
                chk.isClickable = false
                v.findViewById<TextView>(R.id.imgInfo).text =
                    "${item.w}×${item.h}  ${item.ext.uppercase(Locale.ROOT)}"
                v.findViewById<TextView>(R.id.imgFrom).text = "作品 ${item.pageId}"
                ImageLoader.load(item.url, v.findViewById(R.id.imgThumb), item.referer)
                v.setOnClickListener { item.checked = !item.checked; chk.isChecked = item.checked }
                return v
            }
        }
        lv.adapter = adapter
        dlg.findViewById<Button>(R.id.imgAll).setOnClickListener {
            images.forEach { it.checked = true }; adapter.notifyDataSetChanged()
        }
        dlg.findViewById<Button>(R.id.imgNone).setOnClickListener {
            images.forEach { it.checked = false }; adapter.notifyDataSetChanged()
        }
        dlg.findViewById<Button>(R.id.imgClose).setOnClickListener { dlg.dismiss() }
        dlg.findViewById<Button>(R.id.imgNext).setOnClickListener {
            val picked = images.filter { it.checked }
            if (picked.isEmpty()) { toast("至少选一张图片"); return@setOnClickListener }
            dlg.dismiss()
            doDownload(picked)
        }
        dlg.show()
    }

    private fun doDownload(picked: List<PixImage>) {
        if (busy) { toast("正在执行其它任务，请先点“停止”"); return }
        busy = true
        cancel = false
        val total = picked.size
        Thread {
            var ok = 0; var skipped = 0; var failed = 0
            for ((i, item) in picked.withIndex()) {
                if (cancel) break
                status("下载中 ${i + 1}/$total  成功 $ok  跳过 $skipped")
                try {
                    val bos = ByteArrayOutputStream()
                    Net.download(item.url, item.referer, bos)
                    val bytes = bos.toByteArray()
                    if (minKb > 0 && bytes.size < minKb * 1024) { skipped++; continue }
                    val name = String.format(Locale.ROOT, "%s_%03d_%03d.%s",
                        item.pageId, i + 1, System.currentTimeMillis() % 100000, item.ext)
                    saveBytes(name, mimeOf(item.ext), bytes)
                    ok++
                } catch (e: Exception) {
                    failed++
                    android.util.Log.d("ImageExplore", "download fail ${item.url}: ${e.message}")
                }
            }
            busy = false
            val msg = if (cancel) "已停止：成功 $ok，跳过 $skipped，失败 $failed"
                      else "下载完成：成功 $ok，跳过 $skipped，失败 $failed"
            status(msg)
            toast(msg)
        }.start()
    }

    private fun mimeOf(ext: String) = when (ext.lowercase(Locale.ROOT)) {
        "png" -> "image/png"
        "gif" -> "image/gif"
        "webp" -> "image/webp"
        "bmp" -> "image/bmp"
        else -> "image/jpeg"
    }

    private fun saveBytes(name: String, mime: String, bytes: ByteArray) {
        if (dirUri.isNotEmpty()) {
            try {
                val tree = Uri.parse(dirUri)
                val parent = DocumentsContract.buildDocumentUriUsingTree(
                    tree, DocumentsContract.getTreeDocumentId(tree))
                val child = DocumentsContract.createDocument(contentResolver, parent, mime, name)
                    ?: throw IllegalStateException("createDocument returned null")
                contentResolver.openOutputStream(child)?.use { it.write(bytes) }
                    ?: throw IllegalStateException("openOutputStream returned null")
                return
            } catch (e: Exception) {
                android.util.Log.d("ImageExplore", "SAF save failed, fallback: ${e.message}")
            }
        }
        if (Build.VERSION.SDK_INT >= 29) {
            val v = ContentValues().apply {
                put(MediaStore.Downloads.DISPLAY_NAME, name)
                put(MediaStore.Downloads.MIME_TYPE, mime)
                put(MediaStore.Downloads.RELATIVE_PATH,
                    Environment.DIRECTORY_DOWNLOADS + "/图片探索浏览器")
                put(MediaStore.Downloads.IS_PENDING, 1)
            }
            val uri = contentResolver.insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, v)
                ?: throw IllegalStateException("MediaStore insert failed")
            try {
                contentResolver.openOutputStream(uri)?.use { it.write(bytes) }
                v.clear(); v.put(MediaStore.Downloads.IS_PENDING, 0)
                contentResolver.update(uri, v, null, null)
            } catch (e: Exception) {
                contentResolver.delete(uri, null, null)
                throw e
            }
        } else {
            @Suppress("DEPRECATION")
            val dir = File(Environment.getExternalStoragePublicDirectory(
                Environment.DIRECTORY_DOWNLOADS), "图片探索浏览器")
            if (!dir.exists()) dir.mkdirs()
            FileOutputStream(File(dir, name)).use { it.write(bytes) }
        }
    }

    // ---------------- 设置 ----------------

    private fun showSettings() {
        val dlg = Dialog(this)
        dlg.setTitle("下载设置")
        dlg.setContentView(R.layout.dialog_settings)
        val sp = dlg.findViewById<Spinner>(R.id.spFmt)
        val formats = resources.getStringArray(R.array.formats)
        val fi = formats.indexOf(fmt)
        sp.setSelection(if (fi >= 0) fi else 0)
        dlg.findViewById<EditText>(R.id.etMinW).setText(minW.toString())
        dlg.findViewById<EditText>(R.id.etMinH).setText(minH.toString())
        dlg.findViewById<EditText>(R.id.etMinKb).setText(minKb.toString())
        val tvDir = dlg.findViewById<TextView>(R.id.tvDir)
        tvDir.text = if (dirUri.isEmpty()) "未选择（默认存到 下载/图片探索浏览器）"
                     else "已选择：$dirUri"

        dlg.findViewById<Button>(R.id.btnPickDir).setOnClickListener {
            val intent = Intent(Intent.ACTION_OPEN_DOCUMENT_TREE)
            intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION or
                    Intent.FLAG_GRANT_WRITE_URI_PERMISSION or
                    Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION)
            startActivityForResult(intent, 42)
        }
        dlg.findViewById<Button>(R.id.btnSaveSettings).setOnClickListener {
            fun intOf(id: Int): Int = try {
                dlg.findViewById<EditText>(id).text.toString().toInt()
            } catch (e: Exception) { 0 }
            fmt = formats[sp.selectedItemPosition]
            minW = intOf(R.id.etMinW)
            minH = intOf(R.id.etMinH)
            minKb = intOf(R.id.etMinKb)
            prefs.edit()
                .putString("fmt", fmt)
                .putInt("min_w", minW)
                .putInt("min_h", minH)
                .putInt("min_kb", minKb)
                .apply()
            toast("设置已保存")
            dlg.dismiss()
        }
        dlg.show()
    }

    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        if (requestCode == 42 && resultCode == RESULT_OK && data?.data != null) {
            val uri = data.data!!
            try {
                contentResolver.takePersistableUriPermission(uri,
                    Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_GRANT_WRITE_URI_PERMISSION)
            } catch (e: Exception) { }
            dirUri = uri.toString()
            prefs.edit().putString("dir_uri", dirUri).apply()
            toast("保存目录已设置")
        }
    }

    override fun onPause() {
        try {
            prefs.edit().putString("last_url", web.url ?: "").apply()
        } catch (e: Exception) { }
        super.onPause()
    }

    override fun onBackPressed() {
        if (web.canGoBack()) web.goBack() else super.onBackPressed()
    }

    override fun onDestroy() {
        cancel = true
        try {
            CookieManager.getInstance().flush()
        } catch (e: Exception) { }
        super.onDestroy()
    }
}
