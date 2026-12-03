package dev.sentinel.recordshop;

import android.app.Activity;
import android.content.Intent;
import android.graphics.Typeface;
import android.os.Bundle;
import android.util.Log;
import android.view.View;
import android.view.ViewGroup;
import android.view.inputmethod.EditorInfo;
import android.view.inputmethod.InputMethodManager;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.Switch;
import android.widget.TextView;

/** The shop's one list: search the records, keep the ones in stock, open one. */
public class MainActivity extends Activity {
    /** Title, genre, in stock: the same records the demo web site has. */
    static final String[][] RECORDS = {
        {"Box of Rain", "Folk", "yes"}, {"The Black Box", "Jazz", "yes"},
        {"Music Box Dancer", "Pop", "no"}, {"Boxer", "Rock", "yes"},
        {"Jukebox Classics", "Rock", "yes"}, {"Box Set: Volume One", "Classical", "no"},
        {"Cardboard Box Blues", "Blues", "yes"}, {"Blue Train", "Jazz", "yes"},
        {"Abbey Road", "Rock", "yes"}, {"Kind of Blue", "Jazz", "no"},
    };

    static final String TAG = "RecordShop";

    private EditText search;
    private Switch inStock;
    private TextView status;
    private LinearLayout results;
    private boolean searched;

    @Override
    protected void onCreate(Bundle saved) {
        super.onCreate(saved);
        ShopData.open(this);
        int gap = Math.round(16 * getResources().getDisplayMetrics().density);
        LinearLayout page = new LinearLayout(this);
        page.setOrientation(LinearLayout.VERTICAL);
        page.setPadding(gap, gap, gap, gap);
        page.setFitsSystemWindows(true);

        TextView title = new TextView(this);
        title.setId(R.id.title);
        title.setText("Record Shop");
        title.setTextSize(26);
        title.setTypeface(Typeface.DEFAULT_BOLD);
        title.setAccessibilityHeading(true);
        page.addView(title);

        search = new EditText(this);
        search.setId(R.id.search);
        search.setHint("Search records");
        search.setSingleLine(true);
        search.setImeOptions(EditorInfo.IME_ACTION_SEARCH);
        search.setOnEditorActionListener((view, action, event) -> {
            show();
            return true;
        });
        page.addView(search, wide());

        Button button = new Button(this);
        button.setId(R.id.search_button);
        button.setText("Search");
        button.setAllCaps(false);
        button.setOnClickListener(view -> show());
        page.addView(button, wide());

        inStock = new Switch(this);
        inStock.setId(R.id.in_stock);
        inStock.setText("In stock only");
        inStock.setOnCheckedChangeListener((view, on) -> {
            if (searched) {
                show();
            }
        });
        page.addView(inStock, wide());

        status = new TextView(this);
        status.setId(R.id.status);
        status.setText("Type a word and press Search.");
        status.setPadding(0, gap, 0, gap / 2);
        page.addView(status);

        results = new LinearLayout(this);
        results.setId(R.id.results);
        results.setOrientation(LinearLayout.VERTICAL);
        ScrollView scroller = new ScrollView(this);
        scroller.addView(results);
        page.addView(scroller, wide());
        setContentView(page);
    }

    private static LinearLayout.LayoutParams wide() {
        return new LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
    }

    /** List the records whose title has the words that were typed. */
    private void show() {
        searched = true;
        String words = search.getText().toString().trim().toLowerCase();
        results.removeAllViews();
        int found = 0;
        int gap = Math.round(12 * getResources().getDisplayMetrics().density);
        for (int number = 0; number < RECORDS.length; number++) {
            String[] record = RECORDS[number];
            boolean stocked = record[2].equals("yes");
            if (!record[0].toLowerCase().contains(words) || (inStock.isChecked() && !stocked)) {
                continue;
            }
            found++;
            LinearLayout row = new LinearLayout(this);
            row.setOrientation(LinearLayout.VERTICAL);
            row.setPadding(0, gap, 0, gap);
            row.setClickable(true);
            row.setFocusable(true);
            row.setContentDescription(record[0] + ", " + record[1]);
            TextView name = new TextView(this);
            name.setId(R.id.record_title);
            name.setText(record[0]);
            name.setTextSize(18);
            TextView genre = new TextView(this);
            genre.setId(R.id.record_genre);
            genre.setText(record[1]);
            row.addView(name);
            row.addView(genre);
            final int chosen = number;
            row.setOnClickListener(view -> open(chosen));
            results.addView(row, wide());
        }
        status.setText(found == 1 ? "1 record" : found + " records");
        // What the app did, in the device's log: something for a tester to read.
        Log.i(TAG, "Searched for '" + words + "': " + found + " found"
            + (inStock.isChecked() ? ", in stock only" : ""));
        if (found == 0) {
            Log.w(TAG, "Nothing found for '" + words + "'");
        }
        ShopData.searched(this, words, found, inStock.isChecked());
        InputMethodManager keyboard =
            (InputMethodManager) getSystemService(INPUT_METHOD_SERVICE);
        keyboard.hideSoftInputFromWindow(search.getWindowToken(), 0);
    }

    private void open(int number) {
        Log.d(TAG, "Opening record " + (number + 1) + ": " + RECORDS[number][0]);
        Intent intent = new Intent(this, RecordActivity.class);
        intent.putExtra("record", number);
        startActivity(intent);
    }
}
