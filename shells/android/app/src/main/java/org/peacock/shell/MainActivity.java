package org.peacock.shell;

import android.app.Activity;
import android.content.res.ColorStateList;
import android.graphics.Color;
import android.graphics.Typeface;
import android.os.Bundle;
import android.view.Gravity;
import android.view.View;
import android.widget.Button;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import java.nio.charset.StandardCharsets;

/** Native Android host for the generated, C-only PEACOCK program. */
public final class MainActivity extends Activity {
    static { System.loadLibrary("peacock_program"); }

    private static final int BLUSH = Color.rgb(255, 245, 246);
    private static final int PAPER = Color.rgb(255, 253, 253);
    private static final int WINE = Color.rgb(72, 32, 42);
    private static final int CORAL = Color.rgb(255, 72, 90);
    private static final int ACTION = Color.rgb(180, 35, 64);

    private TextView output;
    private volatile boolean running;

    private synchronized native byte[] runPeacock();

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        LinearLayout column = new LinearLayout(this);
        column.setOrientation(LinearLayout.VERTICAL);
        column.setBackgroundColor(BLUSH);
        column.setPadding(dp(20), dp(16), dp(20), dp(16));

        LinearLayout header = new LinearLayout(this);
        header.setGravity(Gravity.CENTER_VERTICAL);
        ImageView mark = new ImageView(this);
        mark.setImageResource(R.drawable.peacock_mark);
        mark.setImportantForAccessibility(ImageView.IMPORTANT_FOR_ACCESSIBILITY_NO);
        header.addView(mark, new LinearLayout.LayoutParams(dp(48), dp(48)));
        TextView title = new TextView(this);
        title.setText("PEACOCK सूत्र");
        title.setTextColor(WINE);
        title.setTextSize(20);
        title.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        title.setPadding(dp(12), 0, 0, 0);
        header.addView(title);
        column.addView(header);
        View accent = new View(this);
        accent.setBackgroundColor(CORAL);
        LinearLayout.LayoutParams accentSize = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, dp(2));
        accentSize.setMargins(0, dp(8), 0, dp(8));
        column.addView(accent, accentSize);
        Button run = new Button(this);
        run.setText("सूत्रं चालय");
        run.setTextColor(Color.WHITE);
        run.setBackgroundTintList(ColorStateList.valueOf(ACTION));
        run.setMinHeight(dp(48));
        run.setAllCaps(false);
        output = new TextView(this);
        output.setTypeface(Typeface.MONOSPACE);
        output.setTextIsSelectable(true);
        output.setTextColor(WINE);
        output.setBackgroundColor(PAPER);
        output.setPadding(dp(16), dp(16), dp(16), dp(16));
        ScrollView scroll = new ScrollView(this);
        scroll.setBackgroundColor(PAPER);
        scroll.setFillViewport(true);
        scroll.addView(output);
        column.addView(run);
        column.addView(scroll, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, 0, 1f));
        setContentView(column);
        run.setOnClickListener(view -> execute());
        execute();
    }

    private int dp(int value) {
        return Math.round(value * getResources().getDisplayMetrics().density);
    }

    private void execute() {
        if (running) return;
        running = true;
        output.setText("चलति…");
        new Thread(() -> {
            String text = new String(runPeacock(), StandardCharsets.UTF_8);
            runOnUiThread(() -> { output.setText(text); running = false; });
        }, "peacock-vm").start();
    }
}
