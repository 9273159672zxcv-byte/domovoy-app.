package org.test.domovoy;

import android.content.Intent;
import android.speech.RecognizerIntent;
import org.kivy.android.PythonActivity;
import java.util.ArrayList;

public class MainActivity extends PythonActivity {
    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        if (requestCode == 1001 && resultCode == RESULT_OK && data != null) {
            ArrayList<String> results = data.getStringArrayListExtra(RecognizerIntent.EXTRA_RESULTS);
            if (results != null && !results.isEmpty()) {
                String text = results.get(0);
                org.kivy.android.PythonActivity.mActivity.runOnUiThread(new Runnable() {
                    @Override
                    public void run() {
                        org.kivy.android.PythonActivity.mActivity.getPythonActivity().onActivityResultFromPython(text);
                    }
                });
            }
        }
    }
}
