import streamlit as st
import sqlite3
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns



# DB connection
conn = sqlite3.connect("food_waste.db", check_same_thread=False)

# ---------- Utility ----------
def load_table(name):
    return pd.read_sql_query(f"SELECT * FROM {name}", conn)

def load_query(query):
    return pd.read_sql_query(query, conn)
import streamlit as st
import sqlite3
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import base64

# ---- Set Background Image ----
def set_bg(image_file):
    import base64
    with open(image_file, "rb") as f:
        data = f.read()
    encoded = base64.b64encode(data).decode()
    st.markdown(
        f"""
        <style>
        .stApp {{
            background-image: url("data:image/png;base64,{encoded}");
            background-size: cover;
        }}
        </style>
        """,
        unsafe_allow_html=True
    )

# Use relative path (works locally + on cloud)
set_bg("assets/bg.jpg")

st.set_page_config(page_title="🍴 Food Waste Dashboard", layout="wide")

# ---------- Sidebar (CRUD operations) ----------
st.sidebar.title("⚙️ Manage Data")

## Add New Food Listing
st.sidebar.markdown("### ➕ Add Food Listing")
with st.sidebar.form("add_listing"):
    food_name = st.text_input("Food Name")
    quantity = st.number_input("Quantity", min_value=1, step=1)
    expiry = st.date_input("Expiry Date")
    provider_id = st.number_input("Provider ID", min_value=1, step=1)
    meal_type = st.selectbox("Meal Type", ["Breakfast","Lunch","Dinner","Snacks","Other"])
    location = st.text_input("Location (City)")
    submit = st.form_submit_button("Add Listing")
    if submit:
        conn.execute(
            "INSERT INTO food_listings (Food_Name, Quantity, Expiry_Date, Provider_ID, Meal_Type, Location) VALUES (?, ?, ?, ?, ?, ?)",
            (food_name, int(quantity), expiry.strftime("%Y-%m-%d"), int(provider_id), meal_type, location)
        )
        conn.commit()
        st.sidebar.success("✅ Listing added")
        st.experimental_rerun()

## Update Claim
st.sidebar.markdown("### 🔄 Update Claim Status")
claim_id = st.sidebar.number_input("Claim ID", min_value=1, step=1)
new_status = st.sidebar.selectbox("New Status", ["Pending","Completed","Cancelled"])
if st.sidebar.button("Update Claim"):
    conn.execute("UPDATE claims SET Status = ? WHERE Claim_ID = ?", (new_status, int(claim_id)))
    conn.commit()
    st.sidebar.success("✅ Claim status updated")
    st.experimental_rerun()

## Delete Food Listing
st.sidebar.markdown("### ❌ Delete Food Listing")
del_id = st.sidebar.number_input("Food Listing ID", min_value=1, step=1)
if st.sidebar.button("Delete Listing"):
    conn.execute("DELETE FROM food_listings WHERE Food_ID = ?", (int(del_id),))
    conn.commit()
    st.sidebar.success("🗑️ Listing deleted")
    st.experimental_rerun()

# ---------- Filters ----------
cities = pd.read_sql("SELECT DISTINCT Location FROM food_listings WHERE Location IS NOT NULL ORDER BY Location", conn)['Location'].tolist()
cities = ["(All)"] + cities
sel_city = st.sidebar.selectbox("Filter by City", cities)

meal_types = pd.read_sql("SELECT DISTINCT Meal_Type FROM food_listings WHERE Meal_Type IS NOT NULL", conn)['Meal_Type'].tolist()
meal_types = ["(All)"] + meal_types
sel_meal_type = st.sidebar.selectbox("Meal Type", meal_types)

provider_ids = pd.read_sql("SELECT DISTINCT Provider_Type FROM food_listings WHERE Provider_Type IS NOT NULL", conn)['Provider_Type'].tolist()
provider_ids = ["(All)"] + provider_ids
sel_provider = st.sidebar.selectbox(" Provider_Type", provider_ids)

# ---------- Main Page ----------
st.title("🍴 Food Waste Management Dashboard")
page = st.sidebar.selectbox("Choose Page", ["View Data", "Analytics Dashboard"])

if page == "View Data":
    st.header("📋 Tables")
    tab1, tab2, tab3, tab4 = st.tabs(["Providers", "Receivers", "Food Listings", "Claims"])

    with tab1:
        df = load_table("providers")
        st.dataframe(df)

    with tab2:
        df = load_table("receivers")
        st.dataframe(df)

    with tab3:
        df = load_table("food_listings")
        # Apply filters
        if sel_city != "(All)":
            df = df[df['Location'] == sel_city]
        if sel_meal_type != "(All)":
            df = df[df['Meal_Type'] == sel_meal_type]
        if sel_provider != "(All)":
            df = df[df['Provider_ID'] == sel_provider]
        st.dataframe(df)

    with tab4:
        df = load_table("claims")
        st.dataframe(df)

else:
    st.header("📊 Analytics Dashboard")
    tabs = st.tabs(["Food Listings", "Providers", "Receivers", "Claims", "Combined Insights"])

    # ---------- TAB 1: Food Listings ----------
    with tabs[0]:
        st.subheader("1️⃣ Total Food Listings per City")
        query = "SELECT Location, COUNT(*) AS Total_Listings FROM food_listings WHERE 1=1"
        if sel_city != "(All)":
            query += f" AND Location = '{sel_city}'"
        query += " GROUP BY Location"
        df1 = load_query(query)
        st.bar_chart(df1.set_index('Location'))

        st.subheader("2️⃣ Total Quantity per Meal Type")
        query = "SELECT Meal_Type, SUM(Quantity) AS Total_Quantity FROM food_listings WHERE 1=1"
        if sel_city != "(All)":
            query += f" AND Location = '{sel_city}'"
        if sel_provider != "(All)":
            query += f" AND Provider_ID = {sel_provider}"
        query += " GROUP BY Meal_Type"
        df2 = load_query(query)
        st.bar_chart(df2.set_index('Meal_Type'))

        st.subheader("3️⃣ Food Expiring in Next 7 Days")
        query = "SELECT * FROM food_listings WHERE julianday(Expiry_Date) - julianday('now') <= 7"
        if sel_city != "(All)":
            query += f" AND Location = '{sel_city}'"
        if sel_meal_type != "(All)":
            query += f" AND Meal_Type = '{sel_meal_type}'"
        df3 = load_query(query)
        st.dataframe(df3)

        st.subheader("4️⃣ Food Listings per Provider")
        query = "SELECT Provider_ID, COUNT(*) AS Listings_Count FROM food_listings WHERE 1=1"
        if sel_city != "(All)":
            query += f" AND Location = '{sel_city}'"
        query += " GROUP BY Provider_ID"
        df4 = load_query(query)
        st.bar_chart(df4.set_index('Provider_ID'))

        st.subheader("5️⃣ Average Quantity per Meal Type")
        query = "SELECT Meal_Type, AVG(Quantity) AS Avg_Quantity FROM food_listings WHERE 1=1"
        if sel_city != "(All)":
            query += f" AND Location = '{sel_city}'"
        if sel_provider != "(All)":
            query += f" AND Provider_ID = {sel_provider}"
        query += " GROUP BY Meal_Type"
        df5 = load_query(query)
        st.bar_chart(df5.set_index('Meal_Type'))

    # ---------- TAB 2: Providers ----------
    with tabs[1]:
        st.subheader("6️⃣ Total Providers by Type")
        df6 = load_query("SELECT Type, COUNT(*) AS Total FROM providers GROUP BY Type")
        st.bar_chart(df6.set_index('Type'))

        st.subheader("7️⃣ Top 5 Providers by Food Listings")
        df7 = load_query("""
            SELECT p.Provider_ID, p.Name, COUNT(f.Food_ID) AS Listings
            FROM providers p
            LEFT JOIN food_listings f ON p.Provider_ID = f.Provider_ID
            GROUP BY p.Provider_ID, p.Name
            ORDER BY Listings DESC
            LIMIT 5;
        """)
        st.bar_chart(df7.set_index('Name')['Listings'])

    # ---------- TAB 3: Receivers ----------
    with tabs[2]:
        st.subheader("8️⃣ Total Receivers per City")
        df8 = load_query("SELECT City, COUNT(*) AS Total_Receivers FROM receivers GROUP BY City")
        st.bar_chart(df8.set_index('City'))

        st.subheader("9️⃣ Receivers by Type")
        df9 = load_query("SELECT Type, COUNT(*) AS Total FROM receivers GROUP BY Type")
        st.bar_chart(df9.set_index('Type'))

    # ---------- TAB 4: Claims ----------
    with tabs[3]:
        st.subheader("10️⃣ Claims by Status")
        df10 = load_query("SELECT Status, COUNT(*) AS Total FROM claims GROUP BY Status")
        st.bar_chart(df10.set_index('Status'))

        st.subheader("11️⃣ Claims per Food Listing")
        df11 = load_query("SELECT Food_ID, COUNT(*) AS Claims_Count FROM claims GROUP BY Food_ID")
        st.bar_chart(df11.set_index('Food_ID'))

        st.subheader("12️⃣ Claims Completed vs Pending")
        df12 = load_query("""
            SELECT 
                SUM(CASE WHEN Status='Completed' THEN 1 ELSE 0 END) AS Completed,
                SUM(CASE WHEN Status='Pending' THEN 1 ELSE 0 END) AS Pending
            FROM claims;
        """)
        st.bar_chart(df12.T)

        st.subheader("13️⃣ Top 5 Claimed Food Items")
        df13 = load_query("""
            SELECT f.Food_Name, COUNT(c.Claim_ID) AS Total_Claims
            FROM food_listings f
            JOIN claims c ON f.Food_ID = c.Food_ID
            GROUP BY f.Food_ID
            ORDER BY Total_Claims DESC
            LIMIT 5;
        """)
        st.bar_chart(df13.set_index('Food_Name')['Total_Claims'])

    # ---------- TAB 5: Combined Insights ----------
    with tabs[4]:
        st.subheader("14️⃣ Food Listings per City & Meal Type")
        query = "SELECT Location, Meal_Type, COUNT(*) AS Count FROM food_listings WHERE 1=1"
        if sel_city != "(All)":
            query += f" AND Location = '{sel_city}'"
        if sel_meal_type != "(All)":
            query += f" AND Meal_Type = '{sel_meal_type}'"
        df14 = load_query(query + " GROUP BY Location, Meal_Type")
        heatmap_data = df14.pivot(index='Location', columns='Meal_Type', values='Count').fillna(0)
        fig, ax = plt.subplots(figsize=(10,5))
        sns.heatmap(heatmap_data, annot=True, fmt=".0f", cmap="YlGnBu", ax=ax)
        st.pyplot(fig)

        st.subheader("15️⃣ Quantity of Food Claimed vs Unclaimed")
        query = """
            SELECT 
                SUM(CASE WHEN c.Claim_ID IS NOT NULL THEN f.Quantity ELSE 0 END) AS Claimed_Quantity,
                SUM(CASE WHEN c.Claim_ID IS NULL THEN f.Quantity ELSE 0 END) AS Unclaimed_Quantity
            FROM food_listings f
            LEFT JOIN claims c ON f.Food_ID = c.Food_ID
            WHERE 1=1
        """
        if sel_city != "(All)":
            query += f" AND f.Location = '{sel_city}'"
        if sel_meal_type != "(All)":
            query += f" AND f.Meal_Type = '{sel_meal_type}'"
        if sel_provider != "(All)":
            query += f" AND f.Provider_ID = {sel_provider}"
        df15 = load_query(query)
        st.bar_chart(df15.T)
