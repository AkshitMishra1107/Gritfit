package `in`.gritfit.companion

import android.content.Intent
import android.os.Build
import android.text.InputType
import android.text.method.PasswordTransformationMethod
import android.view.View
import android.view.ViewGroup
import android.view.WindowManager
import android.widget.EditText
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import org.junit.Assert.assertTrue
import org.junit.Assume.assumeTrue
import org.junit.Test
import org.junit.runner.RunWith

/** Native display protections only. No settings save, credential access or provider request. */
@RunWith(AndroidJUnit4::class)
class GnaniSettingsInstrumentedTest {
    @Test
    fun nativeKeyInputMasksTextAndExcludesCaptureAndAutofill() {
        assumeTrue("Disposable Android emulator required.", Build.HARDWARE in setOf("ranchu", "goldfish"))
        val runner = InstrumentationRegistry.getInstrumentation()
        val screen = runner.startActivitySync(Intent(runner.targetContext, GnaniSettingsActivity::class.java)
            .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
        var keyInput: EditText? = null
        try {
            runner.runOnMainSync {
                val input = findKeyInput(screen.window.decorView)
                assertTrue("Native Gnani key input must exist.", input != null)
                keyInput = input
                requireNotNull(input)
                assertTrue("Native settings must prevent screenshots and screen recording.",
                    screen.window.attributes.flags and WindowManager.LayoutParams.FLAG_SECURE != 0)
                assertTrue("Key input must exclude itself and descendants from autofill.",
                    input.importantForAutofill == View.IMPORTANT_FOR_AUTOFILL_NO_EXCLUDE_DESCENDANTS)
                assertTrue("Key input must retain Android's password transformation.",
                    input.transformationMethod is PasswordTransformationMethod)

                // Synthetic display fixture only. Never click Save or change any consent.
                val fixture = "SyntheticDisplayFixture2947"
                input.setText(fixture)
                val displayed = input.transformationMethod.getTransformation(input.text, input).toString()
                assertTrue("Every synthetic character must be masked in the displayed transformation.",
                    displayed.length == fixture.length && displayed.none { it in fixture })
            }
        } finally {
            runner.runOnMainSync {
                keyInput?.text?.clear()
                screen.finish()
            }
        }
    }

    private fun findKeyInput(view: View): EditText? {
        if (view is EditText &&
            (view.inputType and InputType.TYPE_MASK_VARIATION == InputType.TYPE_TEXT_VARIATION_PASSWORD ||
                view.hint?.toString()?.contains("key", ignoreCase = true) == true)) return view
        if (view is ViewGroup) for (index in 0 until view.childCount)
            findKeyInput(view.getChildAt(index))?.let { return it }
        return null
    }
}
