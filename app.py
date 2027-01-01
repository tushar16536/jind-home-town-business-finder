
import streamlit as st
import pandas as pd
import requests
import pydeck as pdk
import time


# =====================================================
# 1. PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="Jind Business Finder",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)


# =====================================================
# 2. PROFESSIONAL LIGHT THEME
# =====================================================

st.markdown("""
<style>

.stApp {
    background-color: #F4F7FB;
    color: #172554;
}

[data-testid="stMain"] {
    background-color: #F4F7FB;
}

[data-testid="stSidebar"] {
    background-color: #FFFFFF;
    border-right: 1px solid #E2E8F0;
}

h1, h2, h3, h4 {
    color: #172554 !important;
}

.stMarkdown p {
    color: #475569;
}

[data-testid="stMetric"] {
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 12px;
    padding: 18px;
}

[data-testid="stMetricValue"] {
    color: #172554;
}

.stButton button {
    background-color: #2563EB;
    color: white !important;
    border-radius: 8px;
    border: none;
    font-weight: 600;
    min-height: 42px;
}

.stButton button:hover {
    background-color: #1D4ED8;
}

.stDownloadButton button {
    background-color: #16835D;
    color: white !important;
    border-radius: 8px;
    border: none;
}

[data-testid="stDataFrame"] {
    border: 1px solid #E2E8F0;
    border-radius: 10px;
}

[data-testid="stHeader"] {
    background-color: #F4F7FB;
}

[data-testid="stDecoration"] {
    display: none;
}

</style>
""", unsafe_allow_html=True)


# =====================================================
# 3. GOOGLE PLACES API CONFIGURATION
# =====================================================

API_URL = (
    "https://places.googleapis.com/v1/places:searchText"
)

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


# =====================================================
# 4. BUSINESS CATEGORIES
# =====================================================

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


# =====================================================
# 5. FETCH BUSINESS DATA
# =====================================================

def fetch_businesses(category, max_pages):

    businesses = []

    search_text = (
        category + " in Jind, Haryana, India"
    )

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
                    category + " API error: "
                    + response.text[:300]
                )

                break

            data = response.json()

            places = data.get("places", [])

            for place in places:

                name = place.get(
                    "displayName", {}
                ).get(
                    "text", ""
                )

                address = place.get(
                    "formattedAddress", ""
                )

                phone = place.get(
                    "nationalPhoneNumber", ""
                )

                website = place.get(
                    "websiteUri", ""
                )

                location = place.get(
                    "location", {}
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

                    "Website": (
                        website
                        if website
                        else "Not Listed"
                    ),

                    "Website Available": website_status,

                    "Latitude": location.get(
                        "latitude"
                    ),

                    "Longitude": location.get(
                        "longitude"
                    ),

                    "Google Place ID": place.get(
                        "id", ""
                    )

                }

                businesses.append(business)

            page_token = data.get(
                "nextPageToken"
            )

            if not page_token:

                break

            time.sleep(2)

        except requests.exceptions.RequestException as error:

            st.error(
                "Connection error: " + str(error)
            )

            break

    return businesses


# =====================================================
# 6. CLEAN DATA USING PANDAS
# =====================================================

def clean_data(raw_df):

    if raw_df.empty:

        return raw_df.copy(), 0

    df = raw_df.copy()

    original_count = len(df)

    # Remove records without business names

    df["Business Name"] = (
        df["Business Name"]
        .fillna("")
        .astype(str)
        .str.strip()
    )

    df = df[
        df["Business Name"] != ""
    ]

    # Clean address and Place ID

    df["Address"] = (
        df["Address"]
        .fillna("")
        .astype(str)
        .str.strip()
    )

    df["Google Place ID"] = (
        df["Google Place ID"]
        .fillna("")
        .astype(str)
        .str.strip()
    )

    # Standardise website status

    df["Website Available"] = (
        df["Website Available"]
        .fillna("No")
        .astype(str)
        .str.strip()
    )

    # Remove duplicates using Google Place ID

    has_place_id = (
        df["Google Place ID"] != ""
    )

    with_id = df[
        has_place_id
    ].drop_duplicates(
        subset=["Google Place ID"],
        keep="first"
    )

    # For businesses without Place ID,
    # compare their names and addresses.

    without_id = df[
        ~has_place_id
    ].copy()

    without_id["Duplicate Check"] = (

        without_id["Business Name"].str.lower()
        + "|"
        + without_id["Address"].str.lower()

    )

    without_id = without_id.drop_duplicates(
        subset=["Duplicate Check"],
        keep="first"
    )

    without_id = without_id.drop(
        columns=["Duplicate Check"]
    )

    # Combine cleaned records

    df = pd.concat(
        [with_id, without_id],
        ignore_index=True
    )

    # Convert geographical coordinates to numbers

    df["Latitude"] = pd.to_numeric(
        df["Latitude"],
        errors="coerce"
    )

    df["Longitude"] = pd.to_numeric(
        df["Longitude"],
        errors="coerce"
    )

    # Remove invalid coordinates from map data later.
    # Keep the business record in the directory.

    removed_count = (
        original_count - len(df)
    )

    return df.reset_index(drop=True), removed_count


# =====================================================
# 7. SESSION STATE
# =====================================================

if "raw_business_data" not in st.session_state:

    st.session_state.raw_business_data = pd.DataFrame()


if "business_data" not in st.session_state:

    st.session_state.business_data = pd.DataFrame()


if "data_cleaned" not in st.session_state:

    st.session_state.data_cleaned = False


if "removed_duplicates" not in st.session_state:

    st.session_state.removed_duplicates = 0


# =====================================================
# 8. DASHBOARD HEADER
# =====================================================

st.title("Jind Business Finder")

st.caption(
    "HOME TOWN BUSINESS ANALYTICS"
    " | JIND, HARYANA, INDIA"
)

st.divider()


# =====================================================
# 9. SIDEBAR SEARCH SETTINGS
# =====================================================

st.sidebar.title("Business Finder")

st.sidebar.write(
    "Find and analyse local businesses in Jind."
)

st.sidebar.divider()

selected_categories = st.sidebar.multiselect(

    "Select Business Categories",

    BUSINESS_CATEGORIES,

    default=BUSINESS_CATEGORIES

)

max_pages = st.sidebar.selectbox(

    "Pages per Category",

    [1, 2, 3],

    index=1

)

st.sidebar.caption(
    "Each page can return up to 20 results."
)

st.sidebar.divider()


# =====================================================
# 10. MAIN DASHBOARD BUTTONS
# =====================================================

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


# =====================================================
# 11. FETCH BUTTON ACTION
# =====================================================

if fetch_button:

    if not API_KEY:

        st.error(
            "Google API key is missing. "
            "Configure GOOGLE_MAPS_API_KEY "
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

        for index, category in enumerate(
            selected_categories
        ):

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

        # Save original data

        raw_df = pd.DataFrame(
            all_businesses
        )

        st.session_state.raw_business_data = raw_df

        # Display original data until cleaned

        st.session_state.business_data = raw_df.copy()

        st.session_state.data_cleaned = False

        st.session_state.removed_duplicates = 0

        progress.empty()

        status.success(
            "Business data fetched successfully!"
        )

        st.rerun()


# =====================================================
# 12. CLEAN DATA BUTTON ACTION
# =====================================================

if clean_button:

    raw_df = st.session_state.raw_business_data

    if raw_df.empty:

        st.warning(
            "Please fetch business data before cleaning."
        )

    else:

        cleaned_df, removed_count = clean_data(
            raw_df
        )

        st.session_state.business_data = cleaned_df

        st.session_state.data_cleaned = True

        st.session_state.removed_duplicates = removed_count

        st.success(
            "Data cleaning completed successfully!"
        )

        st.rerun()


# =====================================================
# 13. LOAD CURRENT DATA
# =====================================================

df = st.session_state.business_data


# =====================================================
# 14. OVERVIEW
# =====================================================

st.divider()

st.header("Overview")

if df.empty:

    st.info(
        "Welcome to Jind Business Finder. "
        "Select categories from the sidebar and "
        "click Fetch Business Data to begin."
    )

    st.subheader("Project Objective")

    st.write(
        "The objective of this project is to find "
        "businesses in Jind, Haryana, analyse their "
        "website availability and identify potential "
        "website-development leads."
    )

    st.subheader("Technologies Used")

    col1, col2, col3, col4 = st.columns(4)

    col1.info("Python")

    col2.info("Pandas")

    col3.info("Google Places API")

    col4.info("Streamlit")


else:

    # Data cleaning status

    if st.session_state.data_cleaned:

        st.success(
            "Data Status: Cleaned and duplicates removed."
        )

    else:

        st.warning(
            "Data Status: Raw data. "
            "Click Clean Data & Remove Duplicates "
            "to clean the records."
        )

    # Overview numbers

    total_businesses = len(df)

    website_yes = len(
        df[df["Website Available"] == "Yes"]
    )

    website_no = len(
        df[df["Website Available"] == "No"]
    )

    total_categories = df["Category"].nunique()

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Total Businesses",
        total_businesses
    )

    col2.metric(
        "Websites Available",
        website_yes
    )

    col3.metric(
        "No Website Listed",
        website_no
    )

    col4.metric(
        "Categories Covered",
        total_categories
    )

    # Cleaning statistics

    if st.session_state.data_cleaned:

        st.subheader("Data Cleaning Summary")

        clean_col1, clean_col2 = st.columns(2)

        clean_col1.metric(
            "Records Removed",
            st.session_state.removed_duplicates
        )

        clean_col2.metric(
            "Clean Records Remaining",
            len(df)
        )


    # =================================================
    # 15. BUSINESS INSIGHTS
    # =================================================

    st.divider()

    st.header("Business Insights")

    col1, col2 = st.columns(2)

    with col1:

        st.subheader("Website Availability")

        website_chart = pd.DataFrame({

            "Website Status": [
                "Has Website",
                "No Website Listed"
            ],

            "Businesses": [
                website_yes,
                website_no
            ]

        })

        st.bar_chart(
            website_chart.set_index(
                "Website Status"
            )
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
            category_chart.set_index(
                "Category"
            )
        )


    # =================================================
    # 16. REAL GEOGRAPHICAL BUSINESS MAP
    # =================================================

    st.divider()

    st.header("Business Location Map")

    st.write(
        "Explore actual business locations "
        "using geographical coordinates."
    )

    map_data = df.dropna(
        subset=["Latitude", "Longitude"]
    ).copy()

    # Validate geographical coordinates

    map_data = map_data[
        map_data["Latitude"].between(-90, 90)
        &
        map_data["Longitude"].between(-180, 180)
    ]

    if not map_data.empty:

        # Separate businesses into two groups

        no_website = map_data[
            map_data["Website Available"] == "No"
        ].copy()

        has_website = map_data[
            map_data["Website Available"] == "Yes"
        ].copy()

        # Calculate geographical centre

        center_lat = map_data["Latitude"].mean()

        center_lon = map_data["Longitude"].mean()

        # Create map view

        view_state = pdk.ViewState(

            latitude=center_lat,

            longitude=center_lon,

            zoom=12,

            pitch=0

        )

        # Red markers: no website listed

        red_layer = pdk.Layer(

            "ScatterplotLayer",

            data=no_website,

            get_position="[Longitude, Latitude]",

            get_fill_color=[220, 55, 65, 230],

            get_radius=100,

            radius_min_pixels=7,

            radius_max_pixels=15,

            pickable=True,

            auto_highlight=True

        )

        # Green markers: website available

        green_layer = pdk.Layer(

            "ScatterplotLayer",

            data=has_website,

            get_position="[Longitude, Latitude]",

            get_fill_color=[38, 155, 120, 230],

            get_radius=100,

            radius_min_pixels=7,

            radius_max_pixels=15,

            pickable=True,

            auto_highlight=True

        )

        # Hover information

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

        # Create geographical map

        business_map = pdk.Deck(

            layers=[
                red_layer,
                green_layer
            ],

            initial_view_state=view_state,

            map_style=(
                "https://basemaps.cartocdn.com/"
                "gl/positron-gl-style/style.json"
            ),

            tooltip=tooltip

        )

        # Display map

        st.pydeck_chart(

            business_map,

            use_container_width=True,

            height=550

        )

        # Map legend

        st.markdown(
            "🔴 **Red:** No website listed"
        )

        st.markdown(
            "🟢 **Green:** Website available"
        )

        st.caption(
            "Map markers use actual coordinates "
            "returned by Google Places API."
        )

        st.caption(
            "Businesses displayed on map: "
            + str(len(map_data))
        )

    else:

        st.warning(
            "No valid geographical coordinates found. "
            "Please check the Google Places API results."
        )


    # =================================================
    # 17. TOP 20 POTENTIAL LEADS
    # =================================================

    st.divider()

    st.header("Top 20 Potential Leads")

    st.write(
        "Businesses without a website listed "
        "in Google Places."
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
            "No potential leads found in the current data."
        )


    # =================================================
    # 18. COMPLETE BUSINESS DIRECTORY
    # =================================================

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


    # =================================================
    # 19. DOWNLOAD CLEANED BUSINESS DATA
    # =================================================

    st.divider()

    st.header("Download Business Data")

    csv_data = df.to_csv(
        index=False
    ).encode("utf-8")

    st.download_button(

        label="Download Business Data CSV",

        data=csv_data,

        file_name="jind_business_data.csv",

        mime="text/csv"

    )


# =====================================================
# 20. FOOTER
# =====================================================

st.divider()

st.caption(
    "Jind Business Finder | Built using Python, "
    "Pandas, Google Places API and Streamlit."
)

st.caption(
    "Website availability is based on information "
    "returned by Google Places. A missing website "
    "listing does not necessarily mean the business "
    "has no website."
)
