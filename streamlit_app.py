import streamlit as st
import pandas as pd
from datetime import date, datetime, timedelta
from inventory import (
    list_products,
    list_categories,
    add_product,
    update_stock,
    list_unresolved_notifications,
    resolve_notification,
    export_products_to_csv,
    get_latest_update_time,
    get_stock_history,
    get_all_history,
    set_product_expiry,
    clear_product_expiry,
    get_products_with_expiry_range
)

st.set_page_config(page_title="SMART KITCHEN INVENTORY", layout="wide", page_icon="🛒")
st.title("SMART KITCHEN INVENTORY")

menu = st.sidebar.radio("Navigation", ["Dashboard", "Products", "Add Product", "Update Stock", "Low Stock Alerts", "Stock History", "Set Expiry", "Export CSV"])

# ---------- Top cards ----------
def top_cards():
    rows = list_products()
    df = pd.DataFrame(rows, columns=['id','name','stock','min_stock','price','category','last_updated','expiry_date'])
    total_products = len(df)
    low_stock = len(df[df['stock'] < df['min_stock']])
    last_update = get_latest_update_time()
    c1, c2, c3 = st.columns(3)
    c1.metric("Total Products", total_products)
    c2.metric("Low Stock Items", low_stock)
    c3.metric("Last Updated", str(last_update).split(".")[0] if last_update else "N/A")

if menu == "Dashboard":
    st.header("Dashboard")
    top_cards()
    st.subheader("Low stock preview")
    rows = list_products()
    df = pd.DataFrame(rows, columns=['id','name','stock','min_stock','price','category','last_updated','expiry_date'])
    low_df = df[df['stock'] < df['min_stock']]
    if low_df.empty:
        st.success("No low-stock items.")
    else:
        st.dataframe(low_df.style.apply(lambda x: ['background-color: #ffcccc']*len(x), axis=1), use_container_width=True)

if menu == "Products":
    st.header("Products")
    rows = list_products()
    df = pd.DataFrame(rows, columns=['id','name','stock','min_stock','price','category','last_updated','expiry_date'])

    q = st.text_input("🔍 Search product name")
    categories = ["All"] + [c[1] for c in list_categories()]
    cat = st.selectbox("🗂 Filter by category", categories)

    expiry_filter = st.selectbox("Expiry filter", ["All", "Expired", "Expiring in 7 days", "Custom range"])
    dfrom = None; dto = None
    if expiry_filter == "Custom range":
        col1, col2 = st.columns(2)
        dfrom = col1.date_input("From", value=date.today())
        dto = col2.date_input("To", value=date.today() + timedelta(days=30))

    if q:
        df = df[df['name'].str.contains(q, case=False, na=False)]
    if cat != "All":
        df = df[df['category'] == cat]

    today = date.today()
    if expiry_filter == "Expired":
        df = df[df['expiry_date'].notnull() & (pd.to_datetime(df['expiry_date']).dt.date < today)]
    elif expiry_filter == "Expiring in 7 days":
        soon = today + timedelta(days=7)
        df = df[df['expiry_date'].notnull() & (pd.to_datetime(df['expiry_date']).dt.date <= soon) & (pd.to_datetime(df['expiry_date']).dt.date >= today)]
    elif expiry_filter == "Custom range" and dfrom and dto:
        df = df[df['expiry_date'].notnull() & (pd.to_datetime(df['expiry_date']).dt.date >= dfrom) & (pd.to_datetime(df['expiry_date']).dt.date <= dto)]

    def highlight_expiry(row):
        if pd.isna(row['expiry_date']):
            return ['']*len(row)
        exp = pd.to_datetime(row['expiry_date']).date()
        if exp < today:
            return ['background-color: #ffb3b3']*len(row)
        if exp <= today + timedelta(days=7):
            return ['background-color: #fff2cc']*len(row)
        return ['']*len(row)

    st.dataframe(df.style.apply(highlight_expiry, axis=1), use_container_width=True)

if menu == "Add Product":
    st.header("Add Product")
    cat_name = st.text_input("Category name (new or existing)")
    pname = st.text_input("Product name")
    price = st.number_input("Price", min_value=0.0, step=1.0)
    stock = st.number_input("Initial Stock", min_value=0, value=20)
    min_stock = st.number_input("Minimum Stock", min_value=0, value=5)
    expiry = st.date_input("Expiry Date (optional)", value=None)
    if st.button("Add"):
        if not cat_name or not pname:
            st.error("Provide category and product name.")
        else:
            add_product(cat_name.strip(), pname.strip(), stock, min_stock, price if price>0 else None, expiry if expiry else None)
            st.success(f"Added {pname} under {cat_name}")

if menu == "Update Stock":
    st.header("Update Product Stock")
    rows = list_products()
    df = pd.DataFrame(rows, columns=['id','name','stock','min_stock','price','category','last_updated','expiry_date'])
    df['product_label'] = df['name'] + " — " + df['category']
    product = st.selectbox("Choose product", df['product_label'])
    new_stock = st.number_input("New Stock", min_value=0, step=1)
    notify_email = st.text_input("Email (optional for alerts)")
    changed_by = st.text_input("Changed by (name)", value="shopkeeper")

    if st.button("Update"):
        try:
            selected = df[df['product_label'] == product]
            if selected.empty:
                st.error("Product not found.")
            else:
                pid = int(selected['id'].iloc[0])
                new_stock_val = int(new_stock)
                low, msg = update_stock(pid, new_stock_val, notify_email if notify_email else None, changed_by=changed_by)
                if low:
                    st.warning("⚠ LOW STOCK ALERT: " + msg)
                else:
                    st.success("Stock updated successfully!")
        except Exception as e:
            st.error(f"Error updating stock: {e}")

if menu == "Low Stock Alerts":
    st.header("Unresolved Low Stock Notifications")
    notes = list_unresolved_notifications()
    if not notes:
        st.info("No unresolved notifications.")
    else:
        dfn = pd.DataFrame(notes, columns=['nid','pid','product','message','created_at'])
        st.dataframe(dfn, use_container_width=True)
        for _, row in dfn.iterrows():
            if st.button(f"Resolve {row['nid']}", key=f"r{row['nid']}"):
                resolve_notification(row['nid'])
                st.success("Resolved.")
                st.experimental_rerun()

if menu == "Stock History":
    st.header("Stock History")
    rows = list_products()
    dfp = pd.DataFrame(rows, columns=['id','name','stock','min_stock','price','category','last_updated','expiry_date'])
    prod_options = ["All"] + (dfp['name'] + " — " + dfp['category']).tolist()
    selected = st.selectbox("Filter by product (or All)", prod_options)

    if st.button("Refresh"):
        st.experimental_rerun()

    if selected == "All":
        history = get_all_history(limit=500)
    else:
        name_part, cat_part = selected.split(" — ")
        pid = int(dfp[(dfp['name']==name_part) & (dfp['category']==cat_part)]['id'].values[0])
        history = get_stock_history(pid, limit=500)

    if not history:
        st.info("No history records found.")
    else:
        hdf = pd.DataFrame(history, columns=['hid','product_id','product','old_stock','new_stock','changed_by','changed_at'])
        hdf['changed_at'] = pd.to_datetime(hdf['changed_at'])
        st.dataframe(hdf, use_container_width=True, height=450)

if menu == "Set Expiry":
    st.header("Set / Clear Expiry")
    rows = list_products()
    df = pd.DataFrame(rows, columns=['id','name','stock','min_stock','price','category','last_updated','expiry_date'])
    df['product_label'] = df['name'] + " — " + df['category']
    prod = st.selectbox("Product", df['product_label'])
    edate = st.date_input("Expiry date (choose date)")

    if st.button("Set expiry"):
        name_part, cat_part = prod.split(" — ")
        pid = int(df[(df['name']==name_part)&(df['category']==cat_part)]['id'].values[0])
        set_product_expiry(pid, edate)
        st.success(f"Set expiry for {name_part} to {edate}")

    if st.button("Clear expiry"):
        name_part, cat_part = prod.split(" — ")
        pid = int(df[(df['name']==name_part)&(df['category']==cat_part)]['id'].values[0])
        clear_product_expiry(pid)
        st.success(f"Cleared expiry for {name_part}")

if menu == "Export CSV":
    st.header("Export Inventory to CSV")
    if st.button("Export CSV"):
        path = export_products_to_csv("products_export.csv")
        with open(path, "rb") as f:
            st.download_button("Download CSV", f, file_name="products_export.csv")