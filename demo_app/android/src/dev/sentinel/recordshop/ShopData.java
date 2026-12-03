package dev.sentinel.recordshop;

import android.content.ContentValues;
import android.content.Context;
import android.content.SharedPreferences;
import android.database.sqlite.SQLiteDatabase;
import android.database.sqlite.SQLiteOpenHelper;

/**
 * What the shop keeps on the device: its records and the basket in a database,
 * and the last search in the app's preferences. Something for a tester to
 * inspect.
 */
final class ShopData extends SQLiteOpenHelper {
    private ShopData(Context context) {
        super(context, "shop.db", null, 1);
    }

    @Override
    public void onCreate(SQLiteDatabase db) {
        db.execSQL("CREATE TABLE records (id INTEGER PRIMARY KEY, title TEXT NOT NULL, "
            + "genre TEXT NOT NULL, in_stock INTEGER NOT NULL)");
        db.execSQL("CREATE TABLE basket (id INTEGER PRIMARY KEY AUTOINCREMENT, "
            + "record_id INTEGER NOT NULL REFERENCES records(id), "
            + "added_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)");
        for (int number = 0; number < MainActivity.RECORDS.length; number++) {
            String[] record = MainActivity.RECORDS[number];
            ContentValues row = new ContentValues();
            row.put("id", number + 1);
            row.put("title", record[0]);
            row.put("genre", record[1]);
            row.put("in_stock", record[2].equals("yes") ? 1 : 0);
            db.insert("records", null, row);
        }
    }

    @Override
    public void onUpgrade(SQLiteDatabase db, int from, int to) {
        // There is one version.
    }

    /** Make the database when the app is first opened. */
    static void open(Context context) {
        new ShopData(context).getWritableDatabase().close();
    }

    /** Put a record in the basket; its number counts from 0. */
    static void addToBasket(Context context, int number) {
        SQLiteDatabase db = new ShopData(context).getWritableDatabase();
        ContentValues row = new ContentValues();
        row.put("record_id", number + 1);
        db.insert("basket", null, row);
        db.close();
    }

    /** Remember the last search, and how many there have been. */
    static void searched(Context context, String words, int found, boolean inStockOnly) {
        SharedPreferences kept = context.getSharedPreferences("shop", Context.MODE_PRIVATE);
        kept.edit()
            .putString("last_search", words)
            .putInt("last_found", found)
            .putBoolean("in_stock_only", inStockOnly)
            .putInt("searches", kept.getInt("searches", 0) + 1)
            .apply();
    }
}
