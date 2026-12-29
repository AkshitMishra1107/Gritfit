package `in`.gritfit.companion

import android.Manifest
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.Bitmap
import android.graphics.Color
import android.os.Bundle
import android.view.WindowManager
import android.widget.*
import androidx.activity.ComponentActivity
import androidx.activity.result.contract.ActivityResultContracts
import androidx.camera.core.CameraSelector
import androidx.camera.core.ImageCapture
import androidx.camera.core.ImageCaptureException
import androidx.camera.core.ImageProxy
import androidx.camera.core.Preview
import androidx.camera.lifecycle.ProcessCameraProvider
import androidx.camera.view.PreviewView
import androidx.core.content.ContextCompat
import com.google.android.gms.tasks.Tasks
import com.google.mlkit.vision.common.InputImage
import com.google.mlkit.vision.label.ImageLabeling
import com.google.mlkit.vision.label.custom.CustomImageLabelerOptions
import com.google.mlkit.common.model.LocalModel
import com.google.mlkit.vision.label.defaults.ImageLabelerOptions
import com.google.mlkit.vision.pose.PoseDetection
import com.google.mlkit.vision.pose.PoseLandmark
import com.google.mlkit.vision.pose.defaults.PoseDetectorOptions
import org.json.JSONArray
import org.json.JSONObject
import java.util.UUID

internal fun equipmentLabeler() = ImageLabeling.getClient(
    CustomImageLabelerOptions.Builder(LocalModel.Builder().setAssetFilePath("efficientnet_lite0.tflite").build())
        .setConfidenceThreshold(.50f).setMaxResultCount(3).build()
)

// Single-photo checks favour predictable CPU execution over a GPU probe, which
// can crash inside the vendor pipeline on older Android graphics drivers.
internal fun workoutPoseOptions() = PoseDetectorOptions.Builder()
    .setDetectorMode(PoseDetectorOptions.SINGLE_IMAGE_MODE)
    .setPreferredHardwareConfigs(PoseDetectorOptions.CPU)
    .build()

/** In-memory capture only. There is no file output, gallery route or image serialization. */
class CameraAssessmentActivity : ComponentActivity() {
    private lateinit var preview: PreviewView
    private lateinit var status: TextView
    private lateinit var capture: Button
    private var imageCapture: ImageCapture? = null
    private var provider: ProcessCameraProvider? = null
    private var bitmap: Bitmap? = null
    private var working = false
    private var inferencePending = false
    private var modelsReleased = false
    private var lens = CameraSelector.LENS_FACING_BACK
    private val labeler by lazy { ImageLabeling.getClient(ImageLabelerOptions.Builder().setConfidenceThreshold(.4f).build()) }
    private val equipment by lazy { equipmentLabeler() }
    private val poses by lazy { PoseDetection.getClient(workoutPoseOptions()) }
    private val permission = registerForActivityResult(ActivityResultContracts.RequestPermission()) { granted ->
        if (granted) bindCamera() else finishAssessment("uncertain","Camera permission is needed for a new check-in photo.")
    }
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.addFlags(WindowManager.LayoutParams.FLAG_SECURE)
        val layout = LinearLayout(this).apply { orientation=LinearLayout.VERTICAL; setBackgroundColor(Color.rgb(17,20,22)); setPadding(20,24,20,24) }
        layout.addView(TextView(this).apply { text="${if(intent.getStringExtra("phase")=="end") "End" else "Start"} photo check-in"; textSize=23f; setTextColor(Color.WHITE); setPadding(12,12,12,8) })
        val guidance=when(intent.getStringExtra("activity")) {
            "gym" -> "Frame a dumbbell or barbell clearly. Keep others out of the picture."
            "home" -> "Show your exercise pose with space around you."
            else -> "Include your running shoes and the path or track in one shot."
        }
        layout.addView(TextView(this).apply { text="$guidance Photos are checked here and discarded."; textSize=14f; setTextColor(Color.LTGRAY); setPadding(12,8,12,20) })
        preview = PreviewView(this)
        layout.addView(preview,LinearLayout.LayoutParams(-1,0,1f))
        status = TextView(this).apply { text="Camera-only capture · no gallery or saved photos"; setTextColor(Color.LTGRAY); setPadding(12,18,12,10) }
        layout.addView(status)
        capture = Button(this).apply { text="Capture & assess privately"; setOnClickListener { takePhoto() } }
        layout.addView(capture)
        layout.addView(Button(this).apply { text="Switch camera"; setOnClickListener { if(!working) { lens=if(lens==CameraSelector.LENS_FACING_BACK)CameraSelector.LENS_FACING_FRONT else CameraSelector.LENS_FACING_BACK;bindCamera() } } })
        layout.addView(Button(this).apply { text="Cancel"; setOnClickListener { setResult(RESULT_CANCELED); finish() } })
        setContentView(layout)
        if(checkSelfPermission(Manifest.permission.CAMERA)==PackageManager.PERMISSION_GRANTED)bindCamera() else permission.launch(Manifest.permission.CAMERA)
    }
    private fun bindCamera() {
        val future=ProcessCameraProvider.getInstance(this)
        future.addListener({
            if(isFinishing || isDestroyed)return@addListener
            try {
                provider=future.get();provider?.unbindAll()
                val cameraPreview=Preview.Builder().build().also { it.setSurfaceProvider(preview.surfaceProvider) }
                imageCapture=ImageCapture.Builder().setCaptureMode(ImageCapture.CAPTURE_MODE_MINIMIZE_LATENCY).build()
                provider?.bindToLifecycle(this,CameraSelector.Builder().requireLensFacing(lens).build(),cameraPreview,imageCapture)
            } catch (_:Exception) { finishAssessment("uncertain","The camera could not start. Check permissions and try again.") }
        },ContextCompat.getMainExecutor(this))
    }
    private fun takePhoto() {
        val camera=imageCapture ?: return
        if(working)return
        working=true;capture.isEnabled=false;status.text="Capturing in memory, then checking activity context…"
        camera.takePicture(ContextCompat.getMainExecutor(this),object:ImageCapture.OnImageCapturedCallback(){
            override fun onCaptureSuccess(image:ImageProxy) {
                if(isFinishing || isDestroyed){image.close();return}
                try {
                    bitmap=image.toBitmap()
                    val input=InputImage.fromBitmap(checkNotNull(bitmap),image.imageInfo.rotationDegrees)
                    image.close()
                    inferencePending=true
                    val labels=labeler.process(input)
                    val pose=poses.process(input)
                    val objects=equipment.process(input)
                    Tasks.whenAllComplete(labels,pose,objects).addOnCompleteListener {
                        inferencePending=false
                        if(isFinishing || isDestroyed){discardBitmap();releaseModels();return@addOnCompleteListener}
                        if(!labels.isSuccessful || !pose.isSuccessful){discardBitmap();finishAssessment("uncertain","The local AI assessment was unavailable. Your photo was discarded; try again.");return@addOnCompleteListener}
                        val joints=listOf(PoseLandmark.LEFT_SHOULDER,PoseLandmark.RIGHT_SHOULDER,PoseLandmark.LEFT_HIP,PoseLandmark.RIGHT_HIP,PoseLandmark.LEFT_KNEE,PoseLandmark.RIGHT_KNEE,PoseLandmark.LEFT_ANKLE,PoseLandmark.RIGHT_ANKLE)
                        val visible=joints.count { (pose.result.getPoseLandmark(it)?.inFrameLikelihood ?: 0f)>=.7f }>=6
                        val predictions=labels.result + if(objects.isSuccessful) objects.result else emptyList()
                        val verdict=ActivityEvidencePolicy.assess(intent.getStringExtra("activity").orEmpty(),predictions.map { ActivityEvidencePolicy.Label(it.text,it.confidence) },visible)
                        discardBitmap()
                        finishAssessment(verdict.status,verdict.message,verdict)
                    }
                } catch (_:Exception) { inferencePending=false;image.close();discardBitmap();finishAssessment("uncertain","This capture could not be assessed. No photo was saved.") }
            }
            override fun onError(error:ImageCaptureException) { discardBitmap();finishAssessment("uncertain","The camera capture failed. No photo was saved.") }
        })
    }
    private fun discardBitmap(){bitmap?.let { if(!it.isRecycled)it.recycle() };bitmap=null}
    private fun finishAssessment(result: String, message:String, verdict:ActivityEvidencePolicy.Verdict?=null) {
        discardBitmap()
        val assessment=JSONObject().put("activity",ActivityEvidencePolicy.normalize(intent.getStringExtra("activity").orEmpty()))
            .put("matched_categories",JSONArray(verdict?.matched ?: emptyList<String>())).put("confidence",verdict?.confidence ?: 0f)
            .put("engine","bundled_mlkit_context_v1").put("photos_retained",false)
        val output=JSONObject().put("status",result).put("receipt_id",UUID.randomUUID().toString())
            .put("window_id",intent.getStringExtra("window_id")).put("phase",intent.getStringExtra("phase"))
            .put("activity",ActivityEvidencePolicy.normalize(intent.getStringExtra("activity").orEmpty()))
            .put("message",message).put("assessment",assessment)
        setResult(RESULT_OK,Intent().putExtra("assessment",output.toString()));finish()
    }
    private fun releaseModels(){if(modelsReleased||inferencePending)return;modelsReleased=true;labeler.close();equipment.close();poses.close()}
    override fun onDestroy() { provider?.unbindAll();if(!inferencePending)discardBitmap();releaseModels();super.onDestroy() }
}
