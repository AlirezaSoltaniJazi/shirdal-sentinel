// The Record Shop demo app for iOS: the same two screens as the Android one.
// One file and no storyboard, so it builds with the compiler alone.

#import <UIKit/UIKit.h>
#import <sqlite3.h>

// Title, genre, in stock: the same records the demo web site has.
static NSArray<NSArray<NSString *> *> *Records(void) {
    return @[
        @[@"Box of Rain", @"Folk", @"yes"], @[@"The Black Box", @"Jazz", @"yes"],
        @[@"Music Box Dancer", @"Pop", @"no"], @[@"Boxer", @"Rock", @"yes"],
        @[@"Jukebox Classics", @"Rock", @"yes"], @[@"Box Set: Volume One", @"Classical", @"no"],
        @[@"Cardboard Box Blues", @"Blues", @"yes"], @[@"Blue Train", @"Jazz", @"yes"],
        @[@"Abbey Road", @"Rock", @"yes"], @[@"Kind of Blue", @"Jazz", @"no"],
    ];
}

static UILabel *Label(NSString *text, NSString *identifier, CGFloat size, BOOL bold) {
    UILabel *label = [UILabel new];
    label.text = text;
    label.numberOfLines = 0;
    label.font = bold ? [UIFont boldSystemFontOfSize:size] : [UIFont systemFontOfSize:size];
    label.accessibilityIdentifier = identifier;
    if (bold) {
        label.accessibilityTraits = UIAccessibilityTraitHeader;
    }
    return label;
}

static UIStackView *Page(UIViewController *owner) {
    UIStackView *page = [UIStackView new];
    page.axis = UILayoutConstraintAxisVertical;
    page.spacing = 12;
    page.translatesAutoresizingMaskIntoConstraints = NO;
    owner.view.backgroundColor = UIColor.systemBackgroundColor;
    [owner.view addSubview:page];
    UILayoutGuide *safe = owner.view.safeAreaLayoutGuide;
    [NSLayoutConstraint activateConstraints:@[
        [page.topAnchor constraintEqualToAnchor:safe.topAnchor constant:16],
        [page.leadingAnchor constraintEqualToAnchor:safe.leadingAnchor constant:16],
        [page.trailingAnchor constraintEqualToAnchor:safe.trailingAnchor constant:-16],
    ]];
    return page;
}

// What the shop keeps on the device: its records and the basket in a database,
// and the last search in the app's preferences. Something for a tester to
// inspect.
static NSString *ShopFile(void) {
    NSString *folder = NSSearchPathForDirectoriesInDomains(
        NSApplicationSupportDirectory, NSUserDomainMask, YES).firstObject;
    [NSFileManager.defaultManager createDirectoryAtPath:folder
                            withIntermediateDirectories:YES attributes:nil error:nil];
    return [folder stringByAppendingPathComponent:@"shop.sqlite"];
}

static void ShopRun(sqlite3 *db, NSString *statement) {
    sqlite3_exec(db, statement.UTF8String, NULL, NULL, NULL);
}

// Make the database when the app is first opened.
static void ShopOpen(void) {
    BOOL made = [NSFileManager.defaultManager fileExistsAtPath:ShopFile()];
    sqlite3 *db = NULL;
    if (made || sqlite3_open(ShopFile().UTF8String, &db) != SQLITE_OK) {
        return;
    }
    ShopRun(db, @"CREATE TABLE records (id INTEGER PRIMARY KEY, title TEXT NOT NULL, "
                 "genre TEXT NOT NULL, in_stock INTEGER NOT NULL)");
    ShopRun(db, @"CREATE TABLE basket (id INTEGER PRIMARY KEY AUTOINCREMENT, "
                 "record_id INTEGER NOT NULL REFERENCES records(id), "
                 "added_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)");
    NSArray *records = Records();
    for (NSUInteger number = 0; number < records.count; number++) {
        NSArray<NSString *> *record = records[number];
        sqlite3_stmt *row = NULL;
        sqlite3_prepare_v2(db, "INSERT INTO records VALUES (?, ?, ?, ?)", -1, &row, NULL);
        sqlite3_bind_int(row, 1, (int)number + 1);
        sqlite3_bind_text(row, 2, record[0].UTF8String, -1, SQLITE_TRANSIENT);
        sqlite3_bind_text(row, 3, record[1].UTF8String, -1, SQLITE_TRANSIENT);
        sqlite3_bind_int(row, 4, [record[2] isEqualToString:@"yes"] ? 1 : 0);
        sqlite3_step(row);
        sqlite3_finalize(row);
    }
    sqlite3_close(db);
}

// Put a record in the basket; its number counts from 0.
static void ShopAddToBasket(NSInteger number) {
    sqlite3 *db = NULL;
    if (sqlite3_open(ShopFile().UTF8String, &db) == SQLITE_OK) {
        ShopRun(db, [NSString stringWithFormat:
            @"INSERT INTO basket (record_id) VALUES (%ld)", (long)number + 1]);
    }
    sqlite3_close(db);
}

// Remember the last search, and how many there have been.
static void ShopSearched(NSString *words, NSInteger found, BOOL inStockOnly) {
    NSUserDefaults *kept = NSUserDefaults.standardUserDefaults;
    [kept setObject:words forKey:@"last_search"];
    [kept setInteger:found forKey:@"last_found"];
    [kept setBool:inStockOnly forKey:@"in_stock_only"];
    [kept setInteger:[kept integerForKey:@"searches"] + 1 forKey:@"searches"];
}

// One record: what it is, whether it is in stock, and a basket to put it in.
@interface RecordController : UIViewController
@property(nonatomic, copy) NSArray<NSString *> *record;
@property(nonatomic) NSInteger number;
@property(nonatomic, strong) UILabel *status;
@end

@implementation RecordController
- (void)viewDidLoad {
    [super viewDidLoad];
    self.title = self.record[0];
    BOOL stocked = [self.record[2] isEqualToString:@"yes"];
    UIStackView *page = Page(self);
    [page addArrangedSubview:Label(self.record[0], @"detail_title", 26, YES)];
    [page addArrangedSubview:Label(self.record[1], @"detail_genre", 17, NO)];
    [page addArrangedSubview:Label(stocked ? @"In stock" : @"Sold out", @"detail_stock", 17, NO)];
    UIButton *add = [UIButton buttonWithType:UIButtonTypeSystem];
    [add setTitle:@"Add to basket" forState:UIControlStateNormal];
    add.titleLabel.font = [UIFont systemFontOfSize:18];
    add.accessibilityIdentifier = @"add_to_basket";
    add.enabled = stocked;
    [add addTarget:self action:@selector(add) forControlEvents:UIControlEventTouchUpInside];
    [page addArrangedSubview:add];
    self.status = Label(@"", @"detail_status", 17, NO);
    [page addArrangedSubview:self.status];
}

- (void)add {
    self.status.text = [@"Added to your basket: " stringByAppendingString:self.record[0]];
    NSLog(@"Added to the basket: %@", self.record[0]);
    ShopAddToBasket(self.number);
}
@end

// The shop's one list: search the records, keep the ones in stock, open one.
@interface ShopController : UIViewController <UITextFieldDelegate>
@property(nonatomic, strong) UITextField *search;
@property(nonatomic, strong) UISwitch *inStock;
@property(nonatomic, strong) UILabel *status;
@property(nonatomic, strong) UIStackView *results;
@property(nonatomic) BOOL searched;
@end

@implementation ShopController
- (void)viewDidLoad {
    [super viewDidLoad];
    self.navigationItem.title = @"Record Shop";
    self.navigationController.navigationBarHidden = YES;
    UIStackView *page = Page(self);
    [page addArrangedSubview:Label(@"Record Shop", @"title", 26, YES)];

    self.search = [UITextField new];
    self.search.placeholder = @"Search records";
    self.search.borderStyle = UITextBorderStyleRoundedRect;
    self.search.returnKeyType = UIReturnKeySearch;
    self.search.autocorrectionType = UITextAutocorrectionTypeNo;
    self.search.autocapitalizationType = UITextAutocapitalizationTypeNone;
    self.search.accessibilityIdentifier = @"search";
    self.search.delegate = self;
    [page addArrangedSubview:self.search];

    UIButton *button = [UIButton buttonWithType:UIButtonTypeSystem];
    [button setTitle:@"Search" forState:UIControlStateNormal];
    button.titleLabel.font = [UIFont systemFontOfSize:18];
    button.accessibilityIdentifier = @"search_button";
    [button addTarget:self action:@selector(show) forControlEvents:UIControlEventTouchUpInside];
    [page addArrangedSubview:button];

    self.inStock = [UISwitch new];
    self.inStock.accessibilityIdentifier = @"in_stock";
    self.inStock.accessibilityLabel = @"In stock only";
    [self.inStock addTarget:self action:@selector(switched) forControlEvents:UIControlEventValueChanged];
    UILabel *only = Label(@"In stock only", @"in_stock_label", 17, NO);
    only.isAccessibilityElement = NO;
    UIStackView *row = [[UIStackView alloc] initWithArrangedSubviews:@[only, self.inStock]];
    row.axis = UILayoutConstraintAxisHorizontal;
    [page addArrangedSubview:row];

    self.status = Label(@"Type a word and press Search.", @"status", 17, NO);
    [page addArrangedSubview:self.status];

    self.results = [UIStackView new];
    self.results.axis = UILayoutConstraintAxisVertical;
    self.results.spacing = 14;
    [page addArrangedSubview:self.results];
}

- (void)viewWillAppear:(BOOL)animated {
    [super viewWillAppear:animated];
    [self.navigationController setNavigationBarHidden:YES animated:animated];
}

- (BOOL)textFieldShouldReturn:(UITextField *)field {
    [self show];
    return YES;
}

- (void)switched {
    if (self.searched) {
        [self show];
    }
}

// List the records whose title has the words that were typed.
- (void)show {
    self.searched = YES;
    [self.search resignFirstResponder];
    NSString *words = [[self.search.text ?: @"" lowercaseString]
        stringByTrimmingCharactersInSet:NSCharacterSet.whitespaceCharacterSet];
    for (UIView *old in self.results.arrangedSubviews) {
        [old removeFromSuperview];
    }
    NSInteger found = 0;
    NSArray *records = Records();
    for (NSUInteger number = 0; number < records.count; number++) {
        NSArray<NSString *> *record = records[number];
        BOOL stocked = [record[2] isEqualToString:@"yes"];
        BOOL named = words.length == 0 || [[record[0] lowercaseString] containsString:words];
        if (!named || (self.inStock.isOn && !stocked)) {
            continue;
        }
        found++;
        UIStackView *row = [[UIStackView alloc] initWithArrangedSubviews:@[
            Label(record[0], @"record_title", 18, NO), Label(record[1], @"record_genre", 14, NO)
        ]];
        row.axis = UILayoutConstraintAxisVertical;
        row.tag = (NSInteger)number;
        row.userInteractionEnabled = YES;
        [row addGestureRecognizer:[[UITapGestureRecognizer alloc] initWithTarget:self
                                                                           action:@selector(open:)]];
        [self.results addArrangedSubview:row];
    }
    self.status.text = found == 1 ? @"1 record" : [NSString stringWithFormat:@"%ld records", (long)found];
    // What the app did, in the device's log: something for a tester to read.
    NSLog(@"Searched for '%@': %ld found%@", words, (long)found,
          self.inStock.isOn ? @", in stock only" : @"");
    ShopSearched(words, found, self.inStock.isOn);
}

- (void)open:(UITapGestureRecognizer *)tap {
    RecordController *next = [RecordController new];
    next.record = Records()[(NSUInteger)tap.view.tag];
    next.number = tap.view.tag;
    NSLog(@"Opening record %ld: %@", (long)tap.view.tag + 1, next.record[0]);
    [self.navigationController setNavigationBarHidden:NO animated:NO];
    [self.navigationController pushViewController:next animated:YES];
}
@end

@interface AppDelegate : UIResponder <UIApplicationDelegate>
@property(nonatomic, strong) UIWindow *window;
@end

@implementation AppDelegate
- (BOOL)application:(UIApplication *)application
    didFinishLaunchingWithOptions:(NSDictionary *)options {
    ShopOpen();
    self.window = [[UIWindow alloc] initWithFrame:UIScreen.mainScreen.bounds];
    self.window.rootViewController =
        [[UINavigationController alloc] initWithRootViewController:[ShopController new]];
    [self.window makeKeyAndVisible];
    return YES;
}
@end

int main(int argc, char *argv[]) {
    @autoreleasepool {
        return UIApplicationMain(argc, argv, nil, NSStringFromClass([AppDelegate class]));
    }
}
