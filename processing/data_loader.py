import os
import pandas as pd


# =========================
# تنظيف البيانات
# =========================

def clean_dataframe(df):

    # تعبئة القيم الفارغة
    df = df.fillna("")

    # حذف الصفوف المكررة
    df = df.drop_duplicates()

    # تنظيف أسماء الأعمدة
    df.columns = df.columns.str.strip()

    # تنظيف النصوص داخل الخلايا بشكل متين: نطبق strip على الأعمدة النصية فقط
    if hasattr(df, 'columns'):
        for col in df.columns:
            if df[col].dtype == object:
                df[col] = df[col].astype(str).str.strip()
    else:
        # إذا كانت سلسلة
        try:
            df = df.astype(str).str.strip()
        except Exception:
            pass

    return df


# =========================
# تحويل النصوص إلى Chunks
# =========================

def chunk_text(text, chunk_size=300):

    chunks = []

    for i in range(0, len(text), chunk_size):

        chunk = text[i:i + chunk_size]

        chunks.append(chunk)

    return chunks


# =========================
# تحويل الصفوف إلى Documents
# =========================

def create_documents(df, category_name):

    documents = []

    for _, row in df.iterrows():

        # دعم أسماء الأعمدة بأحرف مختلفة: Name/name, Description/description, Location/location
        def pick(*keys):
            for k in keys:
                if k in row.index:
                    val = row.get(k, '')
                    if pd.isna(val):
                        return ''
                    return str(val)
            return ''

        name = pick('Name', 'name', 'title')
        desc = pick('Description', 'description', 'desc')
        loc = pick('Location', 'location', 'place')
        price = pick('Price', 'price')
        currency = pick('Currency', 'currency')
        price_range = pick('Price_Range', 'PriceRange', 'price_range')
        rating = pick('Rating', 'rating')
        reviews_count = pick('ReviewsCount', 'reviews_count', 'Reviews', 'reviews')
        quality = pick('Quality', 'quality')

        # معلومات اتصال وموقع تفصيلية
        contact = pick('Contact', 'contact')
        phone = pick('Phone', 'phone', 'ContactNumber', 'contact_number', 'phone_number')
        email = pick('Email', 'email')
        website = pick('Website', 'website', 'URL', 'url')
        address = pick('Address', 'address')
        opening_hours = pick('OpeningHours', 'opening_hours', 'Hours', 'hours')
        facilities = pick('Facilities', 'facilities', 'Amenities', 'amenities')
        comparison = pick('ComparisonNotes', 'comparison', 'Comparison', 'Notes')

        # إذا كان هناك عمود 'type' أو 'Type' استخدمه كفئة فرعية
        subtype = pick('type', 'Type', 'Category')

        text = f"""
    الفئة: {category_name}
    النوع الفرعي: {subtype}

    الاسم: {name}

    الوصف: {desc}

    الموقع: {loc}

    العنوان: {address}

    السعر: {price} {currency}

    نطاق السعر: {price_range}

    التقييم: {rating}

    عدد التقييمات: {reviews_count}

    الجودة: {quality}

    المرافق: {facilities}

    ساعات العمل: {opening_hours}

    جهات الاتصال: {contact}
    الهاتف: {phone}
    البريد الإلكتروني: {email}
    الموقع الإلكتروني: {website}

    ملاحظات مقارنة: {comparison}
    """

        documents.append(text.strip())

    return documents


# =========================
# تحميل البيانات
# =========================

def load_data():
    # مسار مجلد data بالنسبة لهذا الملف
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'data'))

    xlsx_path = os.path.join(base_dir, 'sanaa_tourism_dataset_template (2).xlsx')
    csv_path = os.path.join(base_dir, 'sanaa_tourism_dataset_template.csv')
    enriched_csv = os.path.join(base_dir, 'places_enriched.csv')
    enriched_jsonl = os.path.join(base_dir, 'places_enriched.jsonl')

    # إذا وُجد CSV المحسّن فحَوّله إلى JSONL تلقائياً عندما لا يكون موجوداً
    # أو عندما يكون CSV أحدث من JSONL (لضمان تحديث نسخة JSONL عند كل ETL)
    try:
        if os.path.exists(enriched_csv):
            need_convert = False
            if not os.path.exists(enriched_jsonl):
                need_convert = True
            else:
                try:
                    if os.path.getmtime(enriched_csv) > os.path.getmtime(enriched_jsonl):
                        need_convert = True
                except Exception:
                    need_convert = True

            if need_convert:
                print(f"Converting {enriched_csv} -> {enriched_jsonl} ...")
                import json
                df_conv = pd.read_csv(enriched_csv)
                df_conv = df_conv.fillna("").astype(str)
                with open(enriched_jsonl, 'w', encoding='utf-8') as out:
                    for rec in df_conv.to_dict(orient='records'):
                        json.dump(rec, out, ensure_ascii=False)
                        out.write('\n')
                print("Conversion complete.")
    except Exception as e:
        print(f"Warning: failed to auto-convert CSV->JSONL: {e}")

    # إنشاء قاعدة بيانات SQLite تلقائياً من CSV المحسّن إن لزم الأمر
    db_path = os.path.join(base_dir, 'places_enriched.db')
    try:
        if os.path.exists(enriched_csv):
            need_db = False
            if not os.path.exists(db_path):
                need_db = True
            else:
                try:
                    if os.path.getmtime(enriched_csv) > os.path.getmtime(db_path):
                        need_db = True
                except Exception:
                    need_db = True

            if need_db:
                print(f"Creating SQLite DB {db_path} from {enriched_csv} ...")
                try:
                    df_db = pd.read_csv(enriched_csv)
                    df_db = df_db.fillna("").astype(str)
                    import sqlite3
                    conn = sqlite3.connect(db_path)
                    df_db.to_sql('places', conn, if_exists='replace', index=False)
                    conn.close()
                    print("SQLite DB created.")
                except Exception as e:
                    print(f"Warning: failed to create SQLite DB: {e}")
    except Exception as e:
        print(f"Warning: SQLite creation check failed: {e}")

    # محاولة قراءة ملف البيانات المحسّن أولاً، ثم ملف الاكسل، وإلا محاولة ملف CSV
    # دعم JSONL المحوّل أولاً
    if os.path.exists(enriched_jsonl):
        # قراءة JSONL إلى DataFrame
        import json
        records = []
        with open(enriched_jsonl, 'r', encoding='utf-8') as fh:
            for line in fh:
                if line.strip():
                    records.append(json.loads(line))

        df_all = pd.DataFrame(records)

        if 'Category' in df_all.columns:
            tourist_places = df_all[df_all['Category'] == 'Tourist_Places']
            hotels = df_all[df_all['Category'] == 'Hotels']
            restaurants = df_all[df_all['Category'] == 'Restaurants']
        else:
            tourist_places = df_all
            hotels = pd.DataFrame(columns=df_all.columns)
            restaurants = pd.DataFrame(columns=df_all.columns)

    elif os.path.exists(enriched_csv):
        df_all = pd.read_csv(enriched_csv)

        if 'Category' in df_all.columns:
            tourist_places = df_all[df_all['Category'] == 'Tourist_Places']
            hotels = df_all[df_all['Category'] == 'Hotels']
            restaurants = df_all[df_all['Category'] == 'Restaurants']
        else:
            tourist_places = df_all
            hotels = pd.DataFrame(columns=df_all.columns)
            restaurants = pd.DataFrame(columns=df_all.columns)

    elif os.path.exists(xlsx_path):
        tourist_places = pd.read_excel(
            xlsx_path,
            sheet_name="Tourist_Places"
        )

        hotels = pd.read_excel(
            xlsx_path,
            sheet_name="Hotels"
        )

        restaurants = pd.read_excel(
            xlsx_path,
            sheet_name="Restaurants"
        )

    elif os.path.exists(csv_path):
        df_all = pd.read_csv(csv_path)

        # إذا كان هناك عمود فئة، نقسم حسب الفئات، وإلا نعتبره مجموعة أماكن سياحية
        if 'Category' in df_all.columns:
            tourist_places = df_all[df_all['Category'] == 'Tourist_Places']
            hotels = df_all[df_all['Category'] == 'Hotels']
            restaurants = df_all[df_all['Category'] == 'Restaurants']
        else:
            tourist_places = df_all
            hotels = pd.DataFrame(columns=df_all.columns)
            restaurants = pd.DataFrame(columns=df_all.columns)

    else:
        raise FileNotFoundError('لم يتم العثور على ملفات البيانات داخل مجلد data/. ضع ملفات البيانات هناك.')

    # تنظيف البيانات
    tourist_places = clean_dataframe(tourist_places)
    hotels = clean_dataframe(hotels)
    restaurants = clean_dataframe(restaurants)

    # تحويل البيانات إلى Documents
    tourist_docs = create_documents(
        tourist_places,
        "مكان سياحي"
    )

    hotel_docs = create_documents(
        hotels,
        "فندق"
    )

    restaurant_docs = create_documents(
        restaurants,
        "مطعم"
    )

    # دمج الوثائق
    all_documents = (
        tourist_docs +
        hotel_docs +
        restaurant_docs
    )

    # Chunking
    chunked_documents = []

    for doc in all_documents:

        chunks = chunk_text(doc)

        chunked_documents.extend(chunks)

    print("Total Chunks:", len(chunked_documents))

    return chunked_documents