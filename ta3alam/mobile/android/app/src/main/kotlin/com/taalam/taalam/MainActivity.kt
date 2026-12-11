package com.taalam.taalam

import android.content.Intent
import android.net.Uri
import android.os.Handler
import android.os.Looper
import androidx.core.content.FileProvider
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel
import java.io.File
import java.net.HttpURLConnection
import java.net.URL

class MainActivity : FlutterActivity() {
    private val channelName = "ta3alam/updater"

    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)
        val handler = Handler(Looper.getMainLooper())
        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, channelName)
            .setMethodCallHandler { call, result ->
                when (call.method) {
                    "filesDir" -> result.success(filesDir.absolutePath)
                    "installApk" -> {
                        val url = call.argument<String>("url")
                        val fileName = call.argument<String>("fileName") ?: "ta3alam-update.apk"
                        if (url.isNullOrBlank()) {
                            result.error("bad_args", "الرابط فاضي", null)
                            return@setMethodCallHandler
                        }
                        Thread {
                            try {
                                val target = File(cacheDir, fileName)
                                if (target.exists()) target.delete()
                                val connection = URL(url).openConnection() as HttpURLConnection
                                connection.instanceFollowRedirects = true
                                connection.connectTimeout = 20000
                                connection.readTimeout = 60000
                                connection.setRequestProperty("User-Agent", "TA3ALAM-Android")
                                connection.connect()
                                val code = connection.responseCode
                                if (code !in 200..299) {
                                    handler.post {
                                        result.error("http", "السيرفر رجع $code", null)
                                    }
                                    return@Thread
                                }
                                val total = connection.contentLength.toLong()
                                var downloaded = 0L
                                connection.inputStream.use { input ->
                                    target.outputStream().use { output ->
                                        val buffer = ByteArray(64 * 1024)
                                        while (true) {
                                            val read = input.read(buffer)
                                            if (read <= 0) break
                                            output.write(buffer, 0, read)
                                            downloaded += read
                                            if (total > 0) {
                                                val percent = (downloaded * 100 / total).toInt()
                                                handler.post {
                                                    flutterEngine.dartExecutor.binaryMessenger.let {
                                                        MethodChannel(it, channelName)
                                                            .invokeMethod("progress", percent)
                                                    }
                                                }
                                            }
                                        }
                                    }
                                }
                                if (target.length() < 1024L) {
                                    handler.post { result.error("download", "الملف اللي اتنزل صغير أو فاضي", null) }
                                    return@Thread
                                }
                                handler.post {
                                    try {
                                        val uri: Uri = FileProvider.getUriForFile(
                                            applicationContext,
                                            "$packageName.fileprovider",
                                            target
                                        )
                                        val intent = Intent(Intent.ACTION_VIEW).apply {
                                            setDataAndType(uri, "application/vnd.android.package-archive")
                                            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
                                            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                                        }
                                        startActivity(intent)
                                        result.success(true)
                                    } catch (e: Exception) {
                                        result.error("install", e.message ?: "مقدرتش أفتح مثبت الحزم", null)
                                    }
                                }
                            } catch (e: Exception) {
                                handler.post { result.error("download", e.message ?: "فشل التنزيل", null) }
                            }
                        }.start()
                    }
                    else -> result.notImplemented()
                }
            }
    }
}
