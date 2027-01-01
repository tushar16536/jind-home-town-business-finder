
import streamlit as st
import pandas as pd
import requests
import time

# ---------------------------------
# 1. PAGE SETTINGS
# ---------------------------------

st.set_page_config(
    page_title="Jind Business Finder",
    page_icon="📊",
    layout="wide"
)

st.title("Jind Home Town Business Finder")
st.write("Find businesses in Jind that need a website.")

# ---------------------------------
# 2. GOOGLE API SETTINGS
# ---------------------------------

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

# ---------------------------------
# 3. BUSINESS CATEGORIES
# ---------------------------------

SEARCH_CATEGORIES = [
    "shops in Jind Haryana",
    "restaurants and cafes in Jind Haryana",
    "hospitals and clinics in Jind Haryana",
    "schools and colleges in Jind Haryana",
    "hotels in Jind Haryana",
    "salons and beauty parlours in Jind Haryana",
    "car and bike dealers in Jind Haryana",
    "professional services in Jind Haryana"
]

# ---------------------------------
# 4. FETCH LIVE DATA
# ---------------------------------

def fetch_businesses(query):

    all_businesses = []
    page_token = None

    for page in range(2):

        payload = {
            "textQuery": query,
            "pageSize": 20,
            "regionCode": "IN",
            "languageCode": "en"
        }

        if page_token:
            payload["pageToken"] = page_token

        response = requests.post(
            API_URL,
            headers=HEADERS,
            json=payload,
            timeout=30
        )

        response.raise_for_status()

        data = response.json()

        businesses = data.get("places", [])

        for business in businesses:

            location = business.get("location", {})

            all_businesses.append({

                "Place ID": business.get("id"),

                "Name": business.get(
                    "displayName", {}
                ).get("text", ""),

                "Address": business.get(
                    "formattedAddress", ""
                ),

                "Latitude": location.get(
                    "latitude"
                ),

                "Longitude": location.get(
                    "longitude"
                ),

                "Phone": business.get(
                    "nationalPhoneNumber", "Not Available"
                ),

                "Website": business.get(
                    "websiteUri", ""
                )

            })

        page_token = data.get("nextPageToken")

        if not page_token:
            break

        time.sleep(2)

    return all_businesses


# ---------------------------------
# 5. COLLECT ALL BUSINESS DATA
# ---------------------------------

if st.button("Fetch Live Business Data"):

    all_data = []

    progress = st.progress(0)

    status = st.empty()

    try:

        for i, category in enumerate(SEARCH_CATEGORIES):

            status.write(
                "Searching: " + category
            )

            results = fetch_businesses(category)

            all_data.extend(results)

            progress.progress(
                (i + 1) / len(SEARCH_CATEGORIES)
            )

        # Convert into Pandas DataFrame

        df = pd.DataFrame(all_data)

        # ---------------------------------
        # 6. DATA CLEANING
        # ---------------------------------

        df = df.drop_duplicates(
            subset=["Place ID"]
        )

        df = df.drop_duplicates(
            subset=["Name", "Address"]
        )

        df = df.dropna(
            subset=["Name", "Address"]
        )

        df = df[
            (df["Name"].str.strip() != "") &
            (df["Address"].str.strip() != "")
        ]

        df = df.fillna("")

        # ---------------------------------
        # 7. WEBSITE YES / NO
        # ---------------------------------

        df["Website Status"] = df["Website"].apply(
            lambda x: "Yes" if str(x).strip() else "No"
        )

        # ---------------------------------
        # 8. INSIGHTS
        # ---------------------------------

        total = len(df)

        website_yes = len(
            df[df["Website Status"] == "Yes"]
        )

        website_no = len(
            df[df["Website Status"] == "No"]
        )

        # ---------------------------------
        # 9. TOP 20 LEADS
        # ---------------------------------

        leads = df[
            df["Website Status"] == "No"
        ].head(20)

        # ---------------------------------
        # 10. SAVE RESULTS IN SESSION
        # ---------------------------------

        st.session_state["business_data"] = df
        st.session_state["leads"] = leads

        status.success("Data collection completed!")

    except requests.exceptions.RequestException as error:

        st.error(
            "Google API request failed: " + str(error)
        )

    except Exception as error:

        st.error(
            "Something went wrong: " + str(error)
        )


# ---------------------------------
# 11. DISPLAY DASHBOARD
# ---------------------------------

if "business_data" in st.session_state:

    df = st.session_state["business_data"]

    leads = st.session_state["leads"]

    total = len(df)

    website_yes = len(
        df[df["Website Status"] == "Yes"]
    )

    website_no = len(
        df[df["Website Status"] == "No"]
    )

    st.divider()

    st.subheader("Project Insights")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Total Organisations",
        total
    )

    col2.metric(
        "Have Website",
        website_yes
    )

    col3.metric(
        "Need Website",
        website_no
    )

    # ---------------------------------
    # 12. WEBSITE ANALYSIS
    # ---------------------------------

    st.subheader("Website Analysis")

    chart_data = pd.DataFrame({

        "Website Status": [
            "Have Website",
            "Need Website"
        ],

        "Organisations": [
            website_yes,
            website_no
        ]

    })

    st.bar_chart(
        chart_data.set_index("Website Status")
    )

    # ---------------------------------
    # 13. BUSINESS LOCATION MAP
    # ---------------------------------

    st.subheader("Business Location Map")

    map_data = df[
        ["Latitude", "Longitude", "Website Status"]
    ].copy()

    map_data["Latitude"] = pd.to_numeric(
        map_data["Latitude"], errors="coerce"
    )

    map_data["Longitude"] = pd.to_numeric(
        map_data["Longitude"], errors="coerce"
    )

    map_data = map_data.dropna(
        subset=["Latitude", "Longitude"]
    )

    map_data["Map Colour"] = map_data[
        "Website Status"
    ].map({
        "Yes": "#55B89C",
        "No": "#D9534F"
    })

    if not map_data.empty:

        st.map(
            map_data,
            latitude="Latitude",
            longitude="Longitude",
            color="Map Colour",
            size=15,
            zoom=11
        )

    # ---------------------------------
    # 14. ALL ORGANISATIONS
    # ---------------------------------

    st.subheader("All Organisations")

    st.dataframe(
        df[
            [
                "Name",
                "Address",
                "Latitude",
                "Longitude",
                "Phone",
                "Website",
                "Website Status"
            ]
        ],
        use_container_width=True
    )

    # ---------------------------------
    # 15. TOP 20 POTENTIAL LEADS
    # ---------------------------------

    st.divider()

    st.subheader("Top 20 Potential Leads")

    st.write(
        "These organisations do not have a website "
        "listed in the Google Places results."
    )

    st.dataframe(
        leads[
            [
                "Name",
                "Address",
                "Latitude",
                "Longitude",
                "Phone",
                "Website Status"
            ]
        ],
        use_container_width=True
    )

    st.write(
        "Total potential leads: ",
        len(leads)
    )
