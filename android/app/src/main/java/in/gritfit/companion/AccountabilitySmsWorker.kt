package `in`.gritfit.companion

import android.content.Context
import androidx.work.CoroutineWorker
import androidx.work.WorkerParameters
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

class AccountabilitySmsWorker(context:Context,parameters:WorkerParameters):CoroutineWorker(context,parameters) {
    override suspend fun doWork():Result=try{withContext(Dispatchers.IO){AccountabilitySms.process(applicationContext)};Result.success()}
        catch(cancelled:CancellationException){throw cancelled}
        catch(_:Exception){if(runAttemptCount<2)Result.retry()else Result.failure()}
}
