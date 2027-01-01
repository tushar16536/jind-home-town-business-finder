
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
# 2. PROFESSIONAL DASHBOARD DESIGN
# =====================================================

st.markdown("""
<style>

/* Application background */

.stApp {
    background-color: #F4F7FB;
    color: #172554;
}

/* Main content */

[data-testid="stMain"] {
    background-color: #F4F7FB;
}

/* Sidebar */

[data-testid="stSidebar"] {
    background-color: #FFFFFF;
    border-right: 1px solid #E2E8F0;
}

/* Sidebar text */

[data-testid="stSidebar"] p,
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] span {
    color: #334155;
}

/* Main headings */

h1, h2, h3 {
    color: #172554 !important;
}

/* Normal text */

.stMarkdown p,
.stCaption {
    color: #475569;
}

/* Dashboard cards */

[data-testid="stMetric"] {
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 12px;
    padding: 18px;
}

/* Metric numbers */

[data-testid="stMetricValue"] {
    color: #172554;
}

/* Buttons */

.stButton button,
.stDownloadButton button {
    background-color: #2563EB;
    color: white !important;
    border-radius: 8px;
    border: none;
    font-weight: 600;
}

/* Dataframe */

[data-testid="stDataFrame"] {
    border: 1px solid #E2E8F0;
    border-radius: 10px;
}

/* Remove decorative background */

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
# 5. FETCH BUSINESS DATA FROM GOOGLE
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
                    category + ": " +
                    response.text[:300]
                )

                break

            data = response.json()

            places = data.get("places", [])

            for place in places:

                name = place.get(
                    "displayName", {}
                ).get(
                    "text", "Not Available"
                )

                address = place.get(
                    "formattedAddress",
                    "Not Available"
                )

                phone = place.get(
                    "nationalPhoneNumber",
                    "Not Available"
                )

                website = place.get(
                    "websiteUri", ""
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

                # Check website availability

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

                    "Latitude": latitude,

                    "Longitude": longitude,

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
                "Google API connection error: "
                + str(error)
            )

            break

    return businesses


# =====================================================
# 6. CLEAN DATA USING PANDAS
# =====================================================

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

    # Remove unnecessary spaces

    df["Business Name"] = (
        df["Business Name"].str.strip()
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

    return df.reset_index(drop=True)


# =====================================================
# 7. SESSION STATE
# =====================================================

if "business_data" not in st.session_state:

    st.session_state.business_data = pd.DataFrame()


# =====================================================
# 8. DASHBOARD HEADER
# =====================================================

st.title("Jind Business Finder")

st.caption(
    "HOME TOWN BUSINESS ANALYTICS"
    "  |  JIND, HARYANA, INDIA"
)

st.divider()


# =====================================================
# 9. SIDEBAR
# =====================================================

st.sidebar.title("Business Finder")

st.sidebar.write(
    "Search and analyse local businesses."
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
    "Each page can return up to 20 businesses."
)

st.sidebar.divider()

fetch_button = st.sidebar.button(

    "Fetch Business Data",

    use_container_width=True

)

st.sidebar.caption(
    "Data is collected from Google Places API."
)


# =====================================================
# 10. FETCH BUTTON ACTION
# =====================================================

if fetch_button:

    if not API_KEY:

        st.error(
            "Google API key is missing. "
            "Please configure it in Streamlit Secrets."
        )

    elif not selected_categories:

        st.warning(
            "Please select at least one category."
        )

    else:

        all_businesses = []

        progress = st.progress(0)

        status = st.empty()

        total_categories = len(
            selected_categories
        )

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
                (index + 1) / total_categories
            )

        df = clean_data(all_businesses)

        st.session_state.business_data = df

        progress.empty()

        status.success(
            "Business data collection completed."
        )

        st.rerun()


# =====================================================
# 11. LOAD BUSINESS DATA
# =====================================================

df = st.session_state.business_data


# =====================================================
# 12. OVERVIEW
# =====================================================

st.header("Overview")

if df.empty:

    st.info(
        "Welcome to Jind Business Finder. "
        "Select your business categories from the "
        "sidebar and click Fetch Business Data."
    )

    st.subheader("Project Objective")

    st.write(
        "This project collects business information "
        "from Jind, Haryana, cleans the data using "
        "Pandas, analyses website availability and "
        "identifies potential website-development leads."
    )

    st.subheader("Project Technology")

    col1, col2, col3, col4 = st.columns(4)

    col1.info("Python")

    col2.info("Pandas")

    col3.info("Google Places API")

    col4.info("Streamlit")

else:

    total_businesses = len(df)

    website_yes = len(
        df[df["Website Available"] == "Yes"]
    )

    website_no = len(
        df[df["Website Available"] == "No"]
    )

    total_categories = df["Category"].nunique()

    # Display dashboard numbers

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


    # =================================================
    # 13. BUSINESS INSIGHTS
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

            "Number of Businesses": [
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
    # 14. REAL GEOGRAPHICAL BUSINESS MAP
    # =================================================

    st.divider()

    st.header("Business Location Map")

    st.write(
        "Explore the geographical locations of "
        "businesses in Jind."
    )

    # Keep only valid geographical coordinates

    map_data = df.dropna(
        subset=["Latitude", "Longitude"]
    ).copy()

    # Keep coordinates within valid geographical ranges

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

        # Centre map on the collected business locations

        center_lat = map_data["Latitude"].mean()

        center_lon = map_data["Longitude"].mean()

        # Create geographical map view

        view_state = pdk.ViewState(

            latitude=center_lat,

            longitude=center_lon,

            zoom=12,

            pitch=0

        )

        # RED MARKERS: No website listed

        red_layer = pdk.Layer(

            "ScatterplotLayer",

            data=no_website,

            get_position=(
                "[Longitude, Latitude]"
            ),

            get_fill_color=[220, 55, 65, 230],

            get_radius=100,

            radius_min_pixels=7,

            radius_max_pixels=15,

            pickable=True,

            auto_highlight=True

        )

        # GREEN MARKERS: Website available

        green_layer = pdk.Layer(

            "ScatterplotLayer",

            data=has_website,

            get_position=(
                "[Longitude, Latitude]"
            ),

            get_fill_color=[38, 155, 120, 230],

            get_radius=100,

            radius_min_pixels=7,

            radius_max_pixels=15,

            pickable=True,

            auto_highlight=True

        )

        # Information displayed when hovering over markers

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

        # Create the complete map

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

        # Display the geographical map

        st.pydeck_chart(

            business_map,

            use_container_width=True,

            height=550

        )

        # Map legend

        legend1, legend2 = st.columns(2)

        with legend1:

            st.markdown(
                "🔴 **Red:** Needs a website "
                "(no website listed)"
            )

        with legend2:

            st.markdown(
                "🟢 **Green:** Has a website"
            )

        st.caption(
            "Markers represent actual business coordinates "
            "returned by Google Places API."
        )

        st.caption(
            f"Businesses shown on map: {len(map_data)}"
        )

    else:

        st.warning(
            "No valid business coordinates were returned "
            "by Google Places. The map cannot display "
            "business locations without coordinates."
        )


    # =================================================
    # 15. TOP 20 POTENTIAL LEADS
    # =================================================

    st.divider()

    st.header("Top 20 Potential Leads")

    st.write(
        "Businesses for which Google Places "
        "did not return a website."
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
            "No potential leads were found "
            "in the collected data."
        )


    # =================================================
    # 16. COMPLETE BUSINESS DIRECTORY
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
    # 17. DOWNLOAD BUSINESS DATA
    # =================================================

    st.divider()

    st.header("Download Business Data")

    csv_file = df.to_csv(
        index=False
    ).encode("utf-8")

    st.download_button(

        label="Download Business Data CSV",

        data=csv_file,

        file_name="jind_business_data.csv",

        mime="text/csv"

    )


# =====================================================
# 18. FOOTER
# =====================================================

st.divider()

st.caption(
    "Jind Business Finder | Python | Pandas | "
    "Google Places API | Streamlit"
)

st.caption(
    "Website availability is based on information "
    "returned by Google Places and is not independently "
    "verified."
)
