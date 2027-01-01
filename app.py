
import streamlit as st
import pandas as pd
import requests
import pydeck as pdk
import time


# ============================================
# 1. PAGE CONFIGURATION
# ============================================

st.set_page_config(
    page_title="Jind Business Finder",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ============================================
# 2. LIGHT DASHBOARD DESIGN
# ============================================

st.markdown("""
<style>

.stApp {
    background-color: #F5F7FB;
    color: #172554;
}

[data-testid="stSidebar"] {
    background-color: #FFFFFF;
}

h1, h2, h3 {
    color: #172554 !important;
}

[data-testid="stMetric"] {
    background: white;
    border: 1px solid #E2E8F0;
    border-radius: 10px;
    padding: 15px;
}

.stButton button {
    background-color: #2563EB;
    color: white !important;
    border-radius: 8px;
    border: none;
    min-height: 42px;
    font-weight: 600;
}

.stDownloadButton button {
    background-color: #16835D;
    color: white !important;
}

[data-testid="stDataFrame"] {
    border: 1px solid #E2E8F0;
    border-radius: 8px;
}

[data-testid="stHeader"] {
    background-color: #F5F7FB;
}

[data-testid="stDecoration"] {
    display: none;
}

</style>
""", unsafe_allow_html=True)


# ============================================
# 3. GOOGLE PLACES API
# ============================================

API_URL = "https://places.googleapis.com/v1/places:searchText"

try:
    API_KEY = st.secrets["GOOGLE_MAPS_API_KEY"]
except Exception:
    API_KEY = ""

HEADERS = {
    "Content-Type": "application/json",
    "X-Goog-Api-Key": API_KEY,
    "X-Goog-FieldMask": (
        "places.id,"
        "places.displayName,"
        "places.formattedAddress,"
        "places.location,"
        "places.nationalPhoneNumber,"
        "places.websiteUri"
    )
}


# ============================================
# 4. BUSINESS CATEGORIES
# ============================================

BUSINESS_CATEGORIES = [
    "Restaurants",
    "Hotels",
    "Hospitals",
    "Clinics",
    "Salons",
    "Gyms",
    "Clothing Stores",
    "Electronics Shops",
    "Furniture Stores",
    "Real Estate Agencies",
    "Coaching Centres",
    "Schools",
    "Cafes",
    "Bakeries",
    "Automobile Dealers"
]


# ============================================
# 5. FETCH BUSINESS DATA
# ============================================

def fetch_businesses(category, pages):

    businesses = []

    search_text = category + " in Jind, Haryana, India"

    for page in range(pages):

        payload = {
            "textQuery": search_text,
            "pageSize": 20
        }

        try:

            response = requests.post(
                API_URL,
                headers=HEADERS,
                json=payload,
                timeout=30
            )

            if response.status_code != 200:

                st.warning(
                    category + ": " + response.text[:250]
                )

                break

            data = response.json()

            places = data.get("places", [])

            for place in places:

                name = place.get(
                    "displayName", {}
                ).get("text", "")

                location = place.get("location", {})

                website = place.get("websiteUri", "")

                business = {

                    "Business Name": name,

                    "Category": category,

                    "Address": place.get(
                        "formattedAddress", ""
                    ),

                    "Phone Number": place.get(
                        "nationalPhoneNumber", ""
                    ),

                    "Website": website if website else "Not Listed",

                    "Website Available": (
                        "Yes" if website else "No"
                    ),

                    "Latitude": location.get("latitude"),

                    "Longitude": location.get("longitude"),

                    "Google Place ID": place.get("id", "")

                }

                businesses.append(business)

            # The API returns up to 20 results per request.
            # This simple version makes one request per category.

            break

        except requests.exceptions.RequestException as error:

            st.error("API connection error: " + str(error))

            break

    return businesses


# ============================================
# 6. CLEAN BUSINESS DATA
# ============================================

def clean_data(df):

    if df.empty:
        return df.copy(), 0

    original_count = len(df)

    df = df.copy()

    # Remove businesses without names

    df["Business Name"] = (
        df["Business Name"]
        .fillna("")
        .astype(str)
        .str.strip()
    )

    df = df[df["Business Name"] != ""]

    # Clean addresses

    df["Address"] = (
        df["Address"]
        .fillna("")
        .astype(str)
        .str.strip()
    )

    # Clean Place IDs

    df["Google Place ID"] = (
        df["Google Place ID"]
        .fillna("")
        .astype(str)
        .str.strip()
    )

    # Remove duplicate Place IDs

    with_id = df[df["Google Place ID"] != ""]

    without_id = df[df["Google Place ID"] == ""].copy()

    with_id = with_id.drop_duplicates(
        subset=["Google Place ID"],
        keep="first"
    )

    # For missing IDs, compare business name and address

    without_id["Check"] = (
        without_id["Business Name"].str.lower()
        + "|"
        + without_id["Address"].str.lower()
    )

    without_id = without_id.drop_duplicates(
        subset=["Check"],
        keep="first"
    )

    without_id = without_id.drop(columns=["Check"])

    # Combine cleaned records

    df = pd.concat(
        [with_id, without_id],
        ignore_index=True
    )

    # Convert coordinates into numeric values

    df["Latitude"] = pd.to_numeric(
        df["Latitude"],
        errors="coerce"
    )

    df["Longitude"] = pd.to_numeric(
        df["Longitude"],
        errors="coerce"
    )

    removed = original_count - len(df)

    return df.reset_index(drop=True), removed


# ============================================
# 7. SESSION STATE
# ============================================

if "raw_data" not in st.session_state:
    st.session_state.raw_data = pd.DataFrame()

if "business_data" not in st.session_state:
    st.session_state.business_data = pd.DataFrame()

if "is_cleaned" not in st.session_state:
    st.session_state.is_cleaned = False

if "removed_count" not in st.session_state:
    st.session_state.removed_count = 0


# ============================================
# 8. DASHBOARD HEADER
# ============================================

st.title("Jind Business Finder")

st.caption(
    "HOME TOWN BUSINESS ANALYTICS | JIND, HARYANA, INDIA"
)

st.divider()


# ============================================
# 9. SIDEBAR
# ============================================

st.sidebar.title("Business Finder")

st.sidebar.write("Search local businesses in Jind.")

selected_categories = st.sidebar.multiselect(
    "Select Business Categories",
    BUSINESS_CATEGORIES,
    default=BUSINESS_CATEGORIES
)

pages = st.sidebar.selectbox(
    "Results per Category",
    [20],
    index=0
)

st.sidebar.caption(
    "Google Places returns up to 20 results per request."
)


# ============================================
# 10. DATA MANAGEMENT BUTTONS
# ============================================

st.header("Data Management")

col1, col2 = st.columns(2)

with col1:

    fetch_button = st.button(
        "Fetch Business Data",
        use_container_width=True
    )

with col2:

    clean_button = st.button(
        "Clean Data & Remove Duplicates",
        use_container_width=True
    )


# ============================================
# 11. FETCH BUSINESS DATA
# ============================================

if fetch_button:

    if not API_KEY:

        st.error("Google API key is missing.")

    elif not selected_categories:

        st.warning("Select at least one category.")

    else:

        all_businesses = []

        progress = st.progress(0)

        status = st.empty()

        for index, category in enumerate(selected_categories):

            status.info("Fetching " + category)

            result = fetch_businesses(category, 1)

            all_businesses.extend(result)

            progress.progress(
                (index + 1) / len(selected_categories)
            )

            time.sleep(0.2)

        raw_df = pd.DataFrame(all_businesses)

        st.session_state.raw_data = raw_df

        st.session_state.business_data = raw_df.copy()

        st.session_state.is_cleaned = False

        st.session_state.removed_count = 0

        progress.empty()

        status.success("Business data fetched successfully!")

        st.rerun()


# ============================================
# 12. CLEAN DATA BUTTON
# ============================================

if clean_button:

    if st.session_state.raw_data.empty:

        st.warning("Fetch business data before cleaning.")

    else:

        cleaned_df, removed = clean_data(
            st.session_state.raw_data
        )

        st.session_state.business_data = cleaned_df

        st.session_state.is_cleaned = True

        st.session_state.removed_count = removed

        st.success("Data cleaning completed successfully!")

        st.rerun()


# ============================================
# 13. LOAD DATA
# ============================================

df = st.session_state.business_data


# ============================================
# 14. OVERVIEW
# ============================================

st.divider()

st.header("Overview")

if df.empty:

    st.info(
        "Welcome! Select business categories from "
        "the sidebar and click Fetch Business Data."
    )

    st.subheader("Project Objective")

    st.write(
        "Find businesses in Jind, Haryana, analyse "
        "their website availability and identify "
        "potential website-development leads."
    )

    st.subheader("Technologies Used")

    col1, col2, col3, col4 = st.columns(4)

    col1.info("Python")

    col2.info("Pandas")

    col3.info("Google Places API")

    col4.info("Streamlit")

else:

    if st.session_state.is_cleaned:

        st.success("Data Status: Cleaned")

    else:

        st.warning("Data Status: Raw - Cleaning pending")

    total = len(df)

    website_yes = len(
        df[df["Website Available"] == "Yes"]
    )

    website_no = len(
        df[df["Website Available"] == "No"]
    )

    categories = df["Category"].nunique()

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Businesses", total)

    col2.metric("Websites Available", website_yes)

    col3.metric("No Website Listed", website_no)

    col4.metric("Categories Covered", categories)

    if st.session_state.is_cleaned:

        st.subheader("Data Cleaning Summary")

        col1, col2 = st.columns(2)

        col1.metric(
            "Records Removed",
            st.session_state.removed_count
        )

        col2.metric(
            "Remaining Records",
            len(df)
        )


    # ========================================
    # 15. BUSINESS INSIGHTS
    # ========================================

    st.divider()

    st.header("Business Insights")

    col1, col2 = st.columns(2)

    with col1:

        st.subheader("Website Availability")

        website_chart = pd.DataFrame({

            "Status": [
                "Website Available",
                "No Website Listed"
            ],

            "Businesses": [
                website_yes,
                website_no
            ]

        })

        st.bar_chart(
            website_chart.set_index("Status")
        )

    with col2:

        st.subheader("Businesses by Category")

        category_chart = (
            df["Category"]
            .value_counts()
            .reset_index()
        )

        category_chart.columns = [
            "Category",
            "Businesses"
        ]

        st.bar_chart(
            category_chart.set_index("Category")
        )


    # ========================================
    # 16. BUSINESS LOCATION MAP
    # ========================================

    st.divider()

    st.header("Business Location Map")

    map_data = df.dropna(
        subset=["Latitude", "Longitude"]
    ).copy()

    map_data = map_data[
        map_data["Latitude"].between(-90, 90)
        &
        map_data["Longitude"].between(-180, 180)
    ]

    if not map_data.empty:

        red_data = map_data[
            map_data["Website Available"] == "No"
        ]

        green_data = map_data[
            map_data["Website Available"] == "Yes"
        ]

        center_lat = map_data["Latitude"].mean()

        center_lon = map_data["Longitude"].mean()

        view = pdk.ViewState(
            latitude=center_lat,
            longitude=center_lon,
            zoom=12,
            pitch=0
        )

        red_layer = pdk.Layer(
            "ScatterplotLayer",
            data=red_data,
            get_position="[Longitude, Latitude]",
            get_fill_color=[220, 55, 65, 230],
            get_radius=100,
            radius_min_pixels=7,
            radius_max_pixels=15,
            pickable=True
        )

        green_layer = pdk.Layer(
            "ScatterplotLayer",
            data=green_data,
            get_position="[Longitude, Latitude]",
            get_fill_color=[38, 155, 120, 230],
            get_radius=100,
            radius_min_pixels=7,
            radius_max_pixels=15,
            pickable=True
        )

        tooltip = {
            "html": """
            <b>{Business Name}</b><br/>
            Category: {Category}<br/>
            Website: {Website Available}<br/>
            Phone: {Phone Number}<br/>
            Address: {Address}
            """,
            "style": {
                "backgroundColor": "white",
                "color": "#172554",
                "fontSize": "13px"
            }
        }

        business_map = pdk.Deck(
            layers=[red_layer, green_layer],
            initial_view_state=view,
            map_style=(
                "https://basemaps.cartocdn.com/"
                "gl/positron-gl-style/style.json"
            ),
            tooltip=tooltip
        )

        st.pydeck_chart(
            business_map,
            use_container_width=True,
            height=500
        )

        st.markdown(
            "🔴 **Red:** Needs a website (no website listed)"
        )

        st.markdown(
            "🟢 **Green:** Website available"
        )

        st.caption(
            "Map markers represent geographical coordinates "
            "returned by Google Places."
        )

    else:

        st.warning(
            "No valid geographical coordinates available."
        )


    # ========================================
    # 17. TOP 20 LEADS
    # ========================================

    st.divider()

    st.header("Top 20 Potential Leads")

    leads = df[
        df["Website Available"] == "No"
    ].head(20)

    if not leads.empty:

        st.dataframe(
            leads[
                [
                    "Business Name",
                    "Category",
                    "Address",
                    "Phone Number",
                    "Website Available"
                ]
            ],
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("No potential leads found.")


    # ========================================
    # 18. COMPLETE BUSINESS DIRECTORY
    # ========================================

    st.divider()

    st.header("Complete Business Directory")

    st.dataframe(
        df[
            [
                "Business Name",
                "Category",
                "Address",
                "Phone Number",
                "Website",
                "Website Available"
            ]
        ],
        use_container_width=True,
        hide_index=True
    )


    # ========================================
    # 19. DOWNLOAD CSV
    # ========================================

    st.divider()

    st.header("Download Business Data")

    csv_data = df.to_csv(
        index=False
    ).encode("utf-8")

    st.download_button(
        "Download Business Data CSV",
        data=csv_data,
        file_name="jind_business_data.csv",
        mime="text/csv"
    )


# ============================================
# 20. FOOTER
# ============================================

st.divider()

st.caption(
    "Jind Business Finder | Python | Pandas | "
    "Google Places API | Streamlit"
)

st.caption(
    "Website availability is based on Google Places "
    "information and has not been independently verified."
)
