package `in`.gritfit.companion

import android.graphics.Bitmap
import android.graphics.Color
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.google.android.gms.tasks.Tasks
import com.google.mlkit.vision.common.InputImage
import com.google.mlkit.vision.label.ImageLabeling
import com.google.mlkit.vision.label.defaults.ImageLabelerOptions
import com.google.mlkit.vision.pose.PoseDetection
import com.google.mlkit.vision.pose.PoseLandmark
import com.google.mlkit.vision.pose.defaults.PoseDetectorOptions
import org.junit.Assert.*
import org.junit.Test
import org.junit.runner.RunWith
import java.util.concurrent.TimeUnit

@RunWith(AndroidJUnit4::class)
class LocalVisionInstrumentedTest {
    @Test fun blankMemoryImageCannotBecomeWorkoutEvidence() {
        val bitmap=Bitmap.createBitmap(480,640,Bitmap.Config.ARGB_8888).apply { eraseColor(Color.LTGRAY) }
        val labeler=ImageLabeling.getClient(ImageLabelerOptions.DEFAULT_OPTIONS)
        val equipment=equipmentLabeler()
        val poseDetector=PoseDetection.getClient(PoseDetectorOptions.Builder().setDetectorMode(PoseDetectorOptions.SINGLE_IMAGE_MODE).build())
        try {
            val input=InputImage.fromBitmap(bitmap,0)
            val labels=Tasks.await(labeler.process(input),30,TimeUnit.SECONDS) +
                Tasks.await(equipment.process(input),30,TimeUnit.SECONDS)
            val pose=Tasks.await(poseDetector.process(input),30,TimeUnit.SECONDS)
            val body=listOf(PoseLandmark.LEFT_SHOULDER,PoseLandmark.RIGHT_SHOULDER,PoseLandmark.LEFT_HIP,PoseLandmark.RIGHT_HIP,PoseLandmark.LEFT_KNEE,PoseLandmark.RIGHT_KNEE).count { (pose.getPoseLandmark(it)?.inFrameLikelihood ?: 0f)>.7f }>=6
            val result=ActivityEvidencePolicy.assess("gym",labels.map { ActivityEvidencePolicy.Label(it.text,it.confidence) },body)
            assertNotEquals("context_match",result.status)
            assertTrue(result.matched.isEmpty())
        }finally{bitmap.recycle();labeler.close();equipment.close();poseDetector.close()}
    }
}
