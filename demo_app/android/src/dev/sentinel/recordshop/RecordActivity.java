package dev.sentinel.recordshop;

import android.app.Activity;
import android.graphics.Typeface;
import android.os.Bundle;
import android.util.Log;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;

/** One record: what it is, whether it is in stock, and a basket to put it in. */
public class RecordActivity extends Activity {
    @Override
    protected void onCreate(Bundle saved) {
        super.onCreate(saved);
        int number = getIntent().getIntExtra("record", 0);
        String[] record = MainActivity.RECORDS[number];
        boolean stocked = record[2].equals("yes");
        int gap = Math.round(16 * getResources().getDisplayMetrics().density);
        LinearLayout page = new LinearLayout(this);
        page.setOrientation(LinearLayout.VERTICAL);
        page.setPadding(gap, gap, gap, gap);
        page.setFitsSystemWindows(true);

        TextView title = new TextView(this);
        title.setId(R.id.detail_title);
        title.setText(record[0]);
        title.setTextSize(26);
        title.setTypeface(Typeface.DEFAULT_BOLD);
        title.setAccessibilityHeading(true);
        page.addView(title);

        TextView genre = new TextView(this);
        genre.setId(R.id.detail_genre);
        genre.setText(record[1]);
        page.addView(genre);

        TextView stock = new TextView(this);
        stock.setId(R.id.detail_stock);
        stock.setText(stocked ? "In stock" : "Sold out");
        stock.setPadding(0, gap, 0, gap);
        page.addView(stock);

        TextView status = new TextView(this);
        status.setId(R.id.detail_status);
        Button add = new Button(this);
        add.setId(R.id.add_to_basket);
        add.setText("Add to basket");
        add.setAllCaps(false);
        add.setEnabled(stocked);
        add.setOnClickListener(view -> {
            status.setText("Added to your basket: " + record[0]);
            Log.i(MainActivity.TAG, "Added to the basket: " + record[0]);
            ShopData.addToBasket(this, number);
        });
        if (!stocked) {
            Log.e(MainActivity.TAG, "Sold out, cannot be ordered: " + record[0]);
        }
        page.addView(add);
        page.addView(status);
        setContentView(page);
        setTitle(record[0]);
    }
}
