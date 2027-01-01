import pydeck as pdk
import streamlit as st
import pandas as pd
import requests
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
# 2. PROFESSIONAL LIGHT THEME
# ============================================

st.markdown("""
<style>

/* Main background */

.stApp,
[data-testid="stAppViewContainer"],
[data-testid="stMain"] {
    background: #F5F7FB !important;
    color: #172554 !important;
}

/* Remove background images and gradients */

.stApp {
    background-image: none !important;
}

/* Force readable text everywhere */

.stApp p,
.stApp span,
.stApp label,
.stApp li,
.stApp div {
    color: inherit;
}

/* Main headings */

h1, h2, h3, h4 {
    color: #172554 !important;
}

/* Normal text */

p, label, li {
    color: #334155 !important;
}

/* Sidebar */

[data-testid="stSidebar"] {
    background: #FFFFFF !important;
    border-right: 1px solid #E2E8F0;
}

[data-testid="stSidebar"] * {
    color: #1E293B !important;
}

/* Header */

[data-testid="stHeader"] {
    background: #F5F7FB !important;
}

/* Content width and spacing */

.block-container {
    max-width: 1450px;
    padding-top: 2rem;
    padding-bottom: 3rem;
}

/* Dashboard title */

.dashboard-title {
    font-size: 36px;
    font-weight: 750;
    color: #172554 !important;
    margin-bottom: 5px;
}

/* Subtitle */

.dashboard-subtitle {
    font-size: 14px;
    color: #64748B !important;
    letter-spacing: 1px;
    margin-bottom: 20px;
}

/* Metric cards */

.metric-card {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 12px;
    padding: 22px;
    min-height: 120px;
    box-shadow: 0 3px 10px rgba(15, 23, 42, 0.04);
}

.metric-label {
    color: #64748B !important;
    font-size: 14px;
    margin-bottom: 12px;
}

.metric-number {
    color: #172554 !important;
    font-size: 30px;
    font-weight: 750;
}

/* Section headings */

.section-title {
    color: #172554 !important;
    font-size: 22px;
    font-weight: 700;
    margin-top: 28px;
    margin-bottom: 14px;
}

/* Welcome card */

.welcome-card {
    background: #FFFFFF;
    border: 1px solid #DCE5F0;
    border-left: 5px solid #2563EB;
    padding: 22px;
    border-radius: 10px;
    margin-top: 10px;
    margin-bottom: 20px;
}

.welcome-card h3 {
    color: #172554 !important;
    margin-top: 0;
}

.welcome-card p {
    color: #475569 !important;
}

/* Project objective */

.objective-card {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 12px;
    padding: 22px;
    margin-top: 12px;
}

.objective-card p {
    color: #475569 !important;
}

/* Buttons */

.stButton > button,
.stDownloadButton > button {
    background: #2563EB !important;
    color: #FFFFFF !important;
    border: none !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
    min-height: 42px;
}

.stButton > button p,
.stDownloadButton > button p {
    color: #FFFFFF !important;
}

.stButton > button:hover,
.stDownloadButton > button:hover {
    background: #1D4ED8 !important;
}

/* Information messages */

[data-testid="stAlert"] {
    background: #EFF6FF !important;
    border: 1px solid #BFDBFE !important;
}

[data-testid="stAlert"] * {
    color: #1E3A8A !important;
}

/* Data tables */

[data-testid="stDataFrame"] {
    background: #FFFFFF !important;
    border: 1px solid #E2E8F0;
    border-radius: 10px;
}

/* Input fields */

.stSelectbox div,
.stMultiSelect div {
    border-radius: 7px;
}

/* Footer */

.footer-text {
    color: #64748B !important;
    font-size: 13px;
    line-height: 1.8;
    margin-top: 20px;
}

/* Hide decorative top line */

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
        "places.websiteUri,"
        "nextPageToken"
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
# 5. FETCH BUSINESS INFORMATION
# ============================================

def fetch_businesses(category, max_pages):

    businesses = []

    search_text = category + " in Jind, Haryana, India"

    page_token = None

    for page in range(max_pages):

        payload = {
            "textQuery": search_text,
            "pageSize": 20
        }

        if page_token:
            payload["pageToken"] = page_token

        try:

            response = requests.post(
                API_URL,
                headers=HEADERS,
                json=payload,
                timeout=30
            )

            if response.status_code != 200:

                st.warning(
                    category + ": " + response.text[:300]
                )

                break

            data = response.json()

            places = data.get("places", [])

            for place in places:

                name = place.get(
                    "displayName", {}
                ).get("text", "Not Available")

                address = place.get(
                    "formattedAddress",
                    "Not Available"
                )

                phone = place.get(
                    "nationalPhoneNumber",
                    "Not Available"
                )

                website = place.get(
                    "websiteUri",
                    ""
                )

                location = place.get(
                    "location", {}
                )

                business = {

                    "Business Name": name,

                    "Category": category,

                    "Address": address,

                    "Phone Number": phone,

                    "Website": website if website else "Not Listed",

                    "Website Available": (
                        "Yes" if website else "No"
                    ),

                    "Latitude": location.get("latitude"),

                    "Longitude": location.get("longitude"),

                    "Google Place ID": place.get("id", "")

                }

                businesses.append(business)

            page_token = data.get("nextPageToken")

            if not page_token:
                break

            time.sleep(2)

        except requests.exceptions.RequestException as error:

            st.error(
                "Connection problem: " + str(error)
            )

            break

    return businesses


# ============================================
# 6. CLEAN BUSINESS DATA
# ============================================

def clean_data(businesses):

    df = pd.DataFrame(businesses)

    if df.empty:
        return df

    # Remove duplicate businesses

    df = df.drop_duplicates(
        subset=["Google Place ID"]
    )

    # Remove businesses without names

    df = df[
        df["Business Name"].notna()
    ]

    df = df[
        df["Business Name"] != "Not Available"
    ]

    # Remove extra spaces

    df["Business Name"] = (
        df["Business Name"].str.strip()
    )

    return df.reset_index(drop=True)


# ============================================
# 7. SAVE DATA DURING APP REFRESHES
# ============================================

if "business_data" not in st.session_state:

    st.session_state.business_data = pd.DataFrame()


# ============================================
# 8. DASHBOARD HEADER
# ============================================

st.markdown("""
<div class="dashboard-title">
    Jind Business Finder
</div>

<div class="dashboard-subtitle">
    HOME TOWN BUSINESS ANALYTICS
    &nbsp; | &nbsp;
    JIND, HARYANA, INDIA
</div>
""", unsafe_allow_html=True)


st.divider()


# ============================================
# 9. WELCOME SECTION
# ============================================

st.markdown("""
<div class="welcome-card">

<h3>Welcome to Jind Business Finder</h3>

<p>
Discover local businesses, analyse their website
availability and identify potential website-development
leads in Jind, Haryana.
</p>

</div>
""", unsafe_allow_html=True)


# ============================================
# 10. SEARCH SETTINGS
# ============================================

st.markdown(
    '<div class="section-title">Business Search</div>',
    unsafe_allow_html=True
)

# Show search settings on the main page
# so users do not need to open the sidebar.

col1, col2 = st.columns([3, 1])

with col1:

    selected_categories = st.multiselect(

        "Select business categories",

        BUSINESS_CATEGORIES,

        default=BUSINESS_CATEGORIES

    )

with col2:

    max_pages = st.selectbox(

        "Pages per category",

        [1, 2, 3],

        index=1

    )


st.caption(
    "Each page can return up to 20 results. "
    "Actual results depend on Google Places coverage."
)


# ============================================
# 11. FETCH BUTTON
# ============================================

fetch_button = st.button(
    "Fetch Business Data",
    type="primary",
    use_container_width=True
)


if fetch_button:

    if not API_KEY:

        st.error(
            "Google API key is missing. "
            "Please configure GOOGLE_MAPS_API_KEY "
            "in Streamlit Secrets."
        )

    elif not selected_categories:

        st.warning(
            "Please select at least one category."
        )

    else:

        all_businesses = []

        progress = st.progress(0)

        status = st.empty()

        total = len(selected_categories)

        for index, category in enumerate(selected_categories):

            status.info(
                "Fetching " + category + "..."
            )

            result = fetch_businesses(
                category,
                max_pages
            )

            all_businesses.extend(result)

            progress.progress(
                (index + 1) / total
            )

        df = clean_data(all_businesses)

        st.session_state.business_data = df

        progress.empty()

        status.success(
            "Business data fetching completed!"
        )

        st.rerun()


# ============================================
# 12. DISPLAY DASHBOARD DATA
# ============================================

df = st.session_state.business_data


if df.empty:

    st.markdown("""
    <div class="objective-card">

    <h3>Project Objective</h3>

    <p>
    The objective of this project is to collect business
    information from Jind, Haryana, clean the data using
    Pandas, analyse website availability and identify
    potential website-development leads.
    </p>

    </div>
    """, unsafe_allow_html=True)

    st.info(
        "Your dashboard is ready. Click the blue "
        "'Fetch Business Data' button above to load "
        "live business information."
    )


else:

    # ========================================
    # 13. CALCULATE DASHBOARD NUMBERS
    # ========================================

    total_businesses = len(df)

    website_yes = len(
        df[df["Website Available"] == "Yes"]
    )

    website_no = len(
        df[df["Website Available"] == "No"]
    )

    categories_count = df["Category"].nunique()


    # ========================================
    # 14. METRIC CARDS
    # ========================================

    st.markdown(
        '<div class="section-title">Overview</div>',
        unsafe_allow_html=True
    )

    col1, col2, col3, col4 = st.columns(4)

    metrics = [
        ("Total Businesses", total_businesses),
        ("Websites Available", website_yes),
        ("No Website Listed", website_no),
        ("Categories Covered", categories_count)
    ]

    columns = [col1, col2, col3, col4]

    for column, metric in zip(columns, metrics):

        with column:

            st.markdown(f"""
            <div class="metric-card">

                <div class="metric-label">
                    {metric[0]}
                </div>

                <div class="metric-number">
                    {metric[1]}
                </div>

            </div>
            """, unsafe_allow_html=True)


    # ========================================
    # 15. BUSINESS INSIGHTS
    # ========================================

    st.markdown(
        '<div class="section-title">Business Insights</div>',
        unsafe_allow_html=True
    )

    col1, col2 = st.columns(2)

    with col1:

        st.markdown("**Website Availability**")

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

        st.markdown("**Businesses by Category**")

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
    # 16. BUSINESS MAP
    # ========================================

    
# ============================================
# 16. REAL BUSINESS LOCATION MAP
# ============================================

st.markdown(
    '<div class="section-title">'
    'Business Location Map'
    '</div>',
    unsafe_allow_html=True
)

# Keep businesses having valid coordinates

map_data = df.dropna(
    subset=["Latitude", "Longitude"]
).copy()

if not map_data.empty:

    # Assign marker colours according to website status

    map_data["Marker Color"] = map_data[
        "Website Available"
    ].apply(
        lambda status:
        [220, 69, 69, 220]
        if status == "No"
        else [38, 155, 120, 220]
    )

    # Prepare information for the map

    map_data = map_data.rename(
        columns={
            "Latitude": "latitude",
            "Longitude": "longitude"
        }
    )

    # Calculate the centre of the business locations

    center_lat = map_data["latitude"].mean()

    center_lon = map_data["longitude"].mean()

    # Create the map view

    view = pdk.ViewState(
        latitude=center_lat,
        longitude=center_lon,
        zoom=12,
        pitch=0
    )

    # Create business location markers

    business_layer = pdk.Layer(

        "ScatterplotLayer",

        data=map_data,

        get_position=[
            "longitude",
            "latitude"
        ],

        get_fill_color="Marker Color",

        get_radius=100,

        radius_min_pixels=6,

        radius_max_pixels=14,

        pickable=True,

        auto_highlight=True

    )

    # Add information when a marker is selected

    tooltip = {
        "html": """
        <b>{Business Name}</b><br/>
        Category: {Category}<br/>
        Website: {Website Available}<br/>
        Phone: {Phone Number}<br/>
        Address: {Address}
        """,

        "style": {
            "backgroundColor": "#FFFFFF",
            "color": "#172554",
            "fontSize": "13px"
        }
    }

    # Create the final geographical map

    deck = pdk.Deck(

        layers=[business_layer],

        initial_view_state=view,

        map_style=(
            "https://basemaps.cartocdn.com/"
            "gl/positron-gl-style/style.json"
        ),

        tooltip=tooltip

    )

    st.pydeck_chart(
        deck,
        use_container_width=True,
        height=550
    )

    # Map legend

    st.markdown("""
    <div style="
        background: white;
        padding: 18px;
        border: 1px solid #E2E8F0;
        border-radius: 10px;
        display: flex;
        gap: 30px;
        flex-wrap: wrap;
        color: #172554;
    ">

        <div style="color: #172554;">
            <span style="color: #DC4545;">●</span>
            <b>Needs a website</b>
        </div>

        <div style="color: #172554;">
            <span style="color: #269B78;">●</span>
            <b>Has a website</b>
        </div>

    </div>
    """, unsafe_allow_html=True)

    st.caption(
        "Map displays actual business coordinates "
        "returned by Google Places API."
    )

else:

    st.warning(
        "No valid business coordinates are available. "
        "Fetch business data again."
    )


    # ========================================
    # 17. TOP 20 POTENTIAL LEADS
    # ========================================

    st.markdown(
        '<div class="section-title">Top 20 Potential Leads</div>',
        unsafe_allow_html=True
    )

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

        st.info(
            "No businesses without a listed website "
            "were found in the returned results."
        )


    # ========================================
    # 18. COMPLETE BUSINESS DIRECTORY
    # ========================================

    st.markdown(
        '<div class="section-title">Complete Business Directory</div>',
        unsafe_allow_html=True
    )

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

    st.markdown(
        '<div class="section-title">Download Data</div>',
        unsafe_allow_html=True
    )

    csv_data = df.to_csv(
        index=False
    ).encode("utf-8")

    st.download_button(

        label="Download Business Data (CSV)",

        data=csv_data,

        file_name="jind_business_data.csv",

        mime="text/csv"

    )


# ============================================
# 20. FOOTER
# ============================================

st.divider()

st.markdown("""
<div class="footer-text">

<b>Jind Business Finder</b><br>

Built using Python, Pandas, Google Places API
and Streamlit.<br>

Business website availability is based on
information returned by Google Places and
has not been independently verified.

</div>
""", unsafe_allow_html=True)
