
import streamlit as st
import pandas as pd
import requests
import time


# ==========================================
# 1. PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="Jind Business Finder",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ==========================================
# 2. PROFESSIONAL LIGHT THEME
# ==========================================

st.markdown("""
<style>

/* Main application background */

.stApp {
    background-color: #F4F7FB !important;
    background-image: none !important;
}

/* Main content area */

[data-testid="stAppViewContainer"] {
    background: #F4F7FB !important;
}

/* Remove Streamlit header background */

[data-testid="stHeader"] {
    background: #F4F7FB !important;
}

/* Sidebar */

[data-testid="stSidebar"] {
    background-color: #FFFFFF !important;
    border-right: 1px solid #E5E7EB;
}

/* Main content spacing */

.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
    max-width: 1450px;
}

/* Main heading */

.main-title {
    font-size: 32px;
    font-weight: 700;
    color: #172554;
    margin-bottom: 5px;
}

/* Subtitle */

.subtitle {
    color: #64748B;
    font-size: 15px;
    margin-bottom: 25px;
}

/* Dashboard cards */

.metric-card {
    background: #FFFFFF;
    padding: 22px;
    border-radius: 12px;
    border: 1px solid #E5EAF1;
    box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
    min-height: 115px;
}

/* Card labels */

.metric-label {
    font-size: 14px;
    color: #64748B;
    margin-bottom: 10px;
}

/* Card values */

.metric-value {
    font-size: 28px;
    font-weight: 700;
    color: #172554;
}

/* Section headings */

.section-heading {
    color: #172554;
    font-size: 21px;
    font-weight: 650;
    margin-top: 25px;
    margin-bottom: 12px;
}

/* Information box */

.info-box {
    background: #FFFFFF;
    padding: 18px;
    border: 1px solid #E5EAF1;
    border-radius: 10px;
    color: #475569;
}

/* Buttons */

.stButton > button {
    background-color: #2563EB;
    color: white;
    border: none;
    border-radius: 8px;
    padding: 10px 20px;
    font-weight: 600;
}

.stButton > button:hover {
    background-color: #1D4ED8;
    color: white;
}

/* Dataframe */

[data-testid="stDataFrame"] {
    background-color: white;
    border-radius: 10px;
}

/* Remove unnecessary decorative background */

[data-testid="stDecoration"] {
    display: none;
}

</style>
""", unsafe_allow_html=True)


# ==========================================
# 3. GOOGLE PLACES API SETTINGS
# ==========================================

API_URL = "https://places.googleapis.com/v1/places:searchText"

API_KEY = st.secrets["GOOGLE_MAPS_API_KEY"]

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


# ==========================================
# 4. BUSINESS CATEGORIES
# ==========================================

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


# ==========================================
# 5. FETCH BUSINESS DATA
# ==========================================

def fetch_businesses(category, max_pages):

    all_businesses = []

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
                    f"Could not fetch {category}: "
                    f"{response.status_code}"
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

                latitude = location.get(
                    "latitude"
                )

                longitude = location.get(
                    "longitude"
                )

                if website:
                    website_status = "Yes"
                else:
                    website_status = "No"

                business = {

                    "Business Name": name,

                    "Category": category,

                    "Address": address,

                    "Phone Number": phone,

                    "Website": website if website else "Not Listed",

                    "Website Available": website_status,

                    "Latitude": latitude,

                    "Longitude": longitude,

                    "Google Place ID": place.get("id", "")

                }

                all_businesses.append(business)

            page_token = data.get("nextPageToken")

            if not page_token:
                break

            time.sleep(2)

        except requests.exceptions.RequestException as error:

            st.warning(f"Connection error: {error}")

            break

    return all_businesses


# ==========================================
# 6. CLEAN DATA USING PANDAS
# ==========================================

def clean_data(businesses):

    df = pd.DataFrame(businesses)

    if df.empty:
        return df

    # Remove duplicate Google Place IDs

    df = df.drop_duplicates(
        subset=["Google Place ID"]
    )

    # Remove records without business names

    df = df[
        df["Business Name"].notna()
    ]

    df = df[
        df["Business Name"] != "Not Available"
    ]

    # Remove unnecessary spaces

    df["Business Name"] = (
        df["Business Name"].str.strip()
    )

    # Remove records without valid coordinates
    # from the map, but keep them in the table.

    return df.reset_index(drop=True)


# ==========================================
# 7. DASHBOARD HEADER
# ==========================================

st.markdown(
    '<div class="main-title">Jind Business Finder</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">'
    'HOME TOWN BUSINESS ANALYTICS '
    '| JIND, HARYANA, INDIA'
    '</div>',
    unsafe_allow_html=True
)

st.divider()


# ==========================================
# 8. SIDEBAR SETTINGS
# ==========================================

st.sidebar.title("Dashboard Settings")

st.sidebar.write(
    "Search and analyse businesses in Jind."
)

st.sidebar.divider()

selected_categories = st.sidebar.multiselect(

    "Select Business Categories",

    BUSINESS_CATEGORIES,

    default=BUSINESS_CATEGORIES

)

max_pages = st.sidebar.slider(

    "Pages per Category",

    min_value=1,

    max_value=3,

    value=2

)

st.sidebar.caption(
    "Each page can return up to 20 results."
)

st.sidebar.divider()

fetch_button = st.sidebar.button(
    "Fetch Business Data",
    use_container_width=True
)


# ==========================================
# 9. FETCH AND STORE DATA
# ==========================================

if "business_data" not in st.session_state:

    st.session_state.business_data = pd.DataFrame()


if fetch_button:

    if not selected_categories:

        st.warning("Please select at least one category.")

    else:

        all_businesses = []

        progress = st.progress(0)

        status = st.empty()

        total_categories = len(selected_categories)

        for index, category in enumerate(selected_categories):

            status.write(
                f"Fetching {category}..."
            )

            result = fetch_businesses(
                category,
                max_pages
            )

            all_businesses.extend(result)

            progress.progress(
                (index + 1) / total_categories
            )

        status.success("Business data fetching completed!")

        df = clean_data(all_businesses)

        st.session_state.business_data = df

        time.sleep(1)

        progress.empty()


# ==========================================
# 10. LOAD DATA
# ==========================================

df = st.session_state.business_data


# ==========================================
# 11. DASHBOARD METRICS
# ==========================================

if df.empty:

    st.info(
        "Welcome! Select your business categories "
        "from the sidebar and click Fetch Business Data "
        "to start analysing businesses in Jind."
    )

    st.markdown(
        '<div class="info-box">'
        '<b>Project Objective</b><br><br>'
        'Find businesses in Jind, Haryana, '
        'analyse their website availability, '
        'and identify potential website-development leads.'
        '</div>',
        unsafe_allow_html=True
    )

else:

    total_businesses = len(df)

    website_yes = len(
        df[df["Website Available"] == "Yes"]
    )

    website_no = len(
        df[df["Website Available"] == "No"]
    )

    categories_count = df["Category"].nunique()

    # --------------------------------------
    # METRIC CARDS
    # --------------------------------------

    st.markdown(
        '<div class="section-heading">Overview</div>',
        unsafe_allow_html=True
    )

    col1, col2, col3, col4 = st.columns(4)

    with col1:

        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">
                Total Businesses
            </div>
            <div class="metric-value">
                {total_businesses}
            </div>
        </div>
        """, unsafe_allow_html=True)

    with col2:

        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">
                Websites Available
            </div>
            <div class="metric-value">
                {website_yes}
            </div>
        </div>
        """, unsafe_allow_html=True)

    with col3:

        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">
                No Website Listed
            </div>
            <div class="metric-value">
                {website_no}
            </div>
        </div>
        """, unsafe_allow_html=True)

    with col4:

        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">
                Categories Covered
            </div>
            <div class="metric-value">
                {categories_count}
            </div>
        </div>
        """, unsafe_allow_html=True)


    # ======================================
    # 12. BUSINESS INSIGHTS
    # ======================================

    st.markdown(
        '<div class="section-heading">'
        'Business Insights'
        '</div>',
        unsafe_allow_html=True
    )

    col1, col2 = st.columns(2)

    with col1:

        st.markdown("**Website Availability**")

        website_chart = pd.DataFrame({

            "Website Status": [
                "Website Available",
                "No Website Listed"
            ],

            "Businesses": [
                website_yes,
                website_no
            ]

        })

        st.bar_chart(
            website_chart.set_index("Website Status")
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


    # ======================================
    # 13. BUSINESS LOCATION MAP
    # ======================================

    st.markdown(
        '<div class="section-heading">'
        'Business Location Map'
        '</div>',
        unsafe_allow_html=True
    )

    map_data = df.dropna(
        subset=["Latitude", "Longitude"]
    )

    if not map_data.empty:

        map_data = map_data.rename(
            columns={
                "Latitude": "latitude",
                "Longitude": "longitude"
            }
        )

        st.map(
            map_data[["latitude", "longitude"]],
            zoom=12
        )

        st.caption(
            f"Showing {len(map_data)} businesses "
            "with available coordinates."
        )

    else:

        st.warning(
            "No location coordinates are available for mapping."
        )


    # ======================================
    # 14. TOP 20 POTENTIAL LEADS
    # ======================================

    st.markdown(
        '<div class="section-heading">'
        'Top 20 Potential Leads'
        '</div>',
        unsafe_allow_html=True
    )

    leads = df[
        df["Website Available"] == "No"
    ].copy()

    leads = leads.head(20)

    if not leads.empty:

        st.caption(
            "Businesses for which Google Places "
            "did not return a website."
        )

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
            "No businesses without a listed website were found."
        )


    # ======================================
    # 15. COMPLETE BUSINESS DIRECTORY
    # ======================================

    st.markdown(
        '<div class="section-heading">'
        'Complete Business Directory'
        '</div>',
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


    # ======================================
    # 16. DOWNLOAD DATA
    # ======================================

    st.markdown(
        '<div class="section-heading">'
        'Download Business Data'
        '</div>',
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


# ==========================================
# 17. FOOTER
# ==========================================

st.divider()

st.caption(
    "Jind Business Finder | Built using Python, "
    "Pandas, Google Places API and Streamlit."
)

st.caption(
    "Website availability represents information "
    "returned by Google Places, not independently "
    "verified website ownership or availability."
)
