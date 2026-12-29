package `in`.gritfit.companion

import org.junit.Assert.*
import org.junit.Test

class ActivityEvidencePolicyTest {
    private fun label(name:String,confidence:Float=.9f)=ActivityEvidencePolicy.Label(name,confidence)
    @Test fun randomFoodCannotCountAsGymEvidence() {
        val result=ActivityEvidencePolicy.assess("gym",listOf(label("Food"),label("Dish")),false)
        assertEquals("retry",result.status);assertTrue(result.matched.isEmpty())
    }
    @Test fun gymEquipmentIsOnlyAnActivityContextMatch() {
        val result=ActivityEvidencePolicy.assess("gym",listOf(label("Dumbbell")),false)
        assertEquals("context_match",result.status)
        assertTrue(result.message.contains("does not prove"))
    }
    @Test fun outdoorsAloneDoesNotEstablishWalking() {
        assertEquals("uncertain",ActivityEvidencePolicy.assess("walk",listOf(label("Tree"),label("Road")),false).status)
        assertEquals("uncertain",ActivityEvidencePolicy.assess("walk",listOf(label("Tree"),label("Road")),true).status)
        assertEquals("context_match",ActivityEvidencePolicy.assess("walking",listOf(label("Tree"),label("Sportswear")),true).status)
    }
    @Test fun homeExerciseNeedsVisibleBodyAndActivityContext() {
        assertEquals("uncertain",ActivityEvidencePolicy.assess("home",listOf(label("Yoga")),false).status)
        assertEquals("context_match",ActivityEvidencePolicy.assess("home",listOf(label("Yoga")),true).status)
        assertEquals("uncertain",ActivityEvidencePolicy.assess("home",listOf(label("Person")),true).status)
    }
    @Test fun noConfidentLabelsAndCustomActivitiesRemainUnknown() {
        assertEquals("uncertain",ActivityEvidencePolicy.assess("gym",listOf(label("Dumbbell",.1f),label("Gym",Float.NaN)),true).status)
        assertEquals("uncertain",ActivityEvidencePolicy.assess("custom",listOf(label("Gym")),true).status)
        assertEquals("uncertain",ActivityEvidencePolicy.assess("run",emptyList(),false).status)
    }
}
