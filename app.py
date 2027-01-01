
import streamlit as st
import pandas as pd
import requests
import time

# Page settings
st.set_page_config(
    page_title="Jind Business Finder",
    page_icon="📊",
    layout="wide"
)

# Dashboard design
st.markdown("""
<style>
.stApp {
    background-color: #F5F8F6;
}

.block-container {
    padding-top: 2rem;
    max-width: 1400px;
}

h1, h2, h3 {
    color: #245C43;
}

.metric-box {
    background-color: white;
    padding: 20px;
    border-radius: 12px;
    border: 1px solid #DCE9E0;
}

div.stButton > button {
    background-color: #27845F;
    color: white;
    border-radius: 8px;
    border: none;
}

</style>
""", unsafe_allow_html=True)


# Main heading
st.title("Jind Home Town Business Finder")

st.write(
    "A business analytics project to find local "
    "businesses in Jind, Haryana."
)

st.caption("Data Analytics | Winter Internship 2026-27")

st.divider()


# Google API key
try:
    api_key = st.secrets["GOOGLE_MAPS_API_KEY"]
except Exception:
    api_key = ""


# Google Places API URL
url = "https://places.googleapis.com/v1/places:searchText"


# Business categories
categories = [
    "shops in Jind Haryana",
    "restaurants in Jind Haryana",
    "hospitals in Jind Haryana",
    "schools in Jind Haryana",
    "hotels in Jind Haryana",
    "salons in Jind Haryana",
    "car dealers in Jind Haryana",
    "professional services in Jind Haryana"
]


# Function to collect business data
def get_businesses(category):

    business_list = []
    next_page = None

    for page in range(2):

        headers = {
            "Content-Type": "application/json",
            "X-Goog-Api-Key": api_key,
            "X-Goog-FieldMask":
                "places.id,"
                "places.displayName,"
                "places.formattedAddress,"
                "places.location,"
                "places.nationalPhoneNumber,"
                "places.websiteUri,"
                "places.primaryTypeDisplayName,"
                "nextPageToken"
        }

        data = {
            "textQuery": category,
            "pageSize": 20,
            "regionCode": "IN"
        }

        if next_page:
            data["pageToken"] = next_page

        response = requests.post(
            url,
            headers=headers,
            json=data,
            timeout=30
        )

        response.raise_for_status()

        result = response.json()

        for place in result.get("places", []):

            location = place.get("location", {})

            name = place.get(
                "displayName", {}
            ).get("text", "")

            address = place.get(
                "formattedAddress", ""
            )

            phone = place.get(
                "nationalPhoneNumber", ""
            )

            website = place.get(
                "websiteUri", ""
            )

            business_type = place.get(
                "primaryTypeDisplayName", {}
            ).get("text", category.split(" in ")[0])

            latitude = location.get("latitude")

            longitude = location.get("longitude")

            business_list.append({
                "Place ID": place.get("id", ""),
                "Business Name": name,
                "Category": business_type,
                "Address": address,
                "Phone": phone,
                "Website": website,
                "Latitude": latitude,
                "Longitude": longitude
            })

        next_page = result.get("nextPageToken")

        if not next_page:
            break

        time.sleep(2)

    return business_list


# Sidebar
st.sidebar.title("Project Controls")

st.sidebar.write("Location: Jind, Haryana")

st.sidebar.write("Select the button below to collect live data.")

fetch = st.sidebar.button(
    "Fetch Business Data",
    use_container_width=True
)


# Collect business data
if fetch:

    if not api_key:

        st.error("Google API key is missing.")

    else:

        all_businesses = []

        progress = st.progress(0)

        try:

            for i in range(len(categories)):

                st.write(
                    "Searching: " + categories[i]
                )

                business_data = get_businesses(
                    categories[i]
                )

                all_businesses.extend(business_data)

                progress.progress(
                    (i + 1) / len(categories)
                )

            # Convert data into DataFrame
            df = pd.DataFrame(all_businesses)

            # Remove duplicate businesses
            df = df.drop_duplicates(
                subset="Place ID"
            )

            df = df.drop_duplicates(
                subset=["Business Name", "Address"]
            )

            # Remove empty business records
            df = df.dropna(
                subset=["Business Name", "Address"]
            )

            df = df[
                (df["Business Name"].str.strip() != "") &
                (df["Address"].str.strip() != "")
            ].copy()

            # Check website availability
            df["Website Status"] = "No"

            df.loc[
                df["Website"].notna() &
                (df["Website"].str.strip() != ""),
                "Website Status"
            ] = "Yes"

            # Save data
            st.session_state["business_data"] = df

            st.success("Business data collected successfully!")

        except Exception as e:

            st.error("Error while collecting data: " + str(e))


# Show dashboard
if "business_data" in st.session_state:

    df = st.session_state["business_data"]

    total_businesses = len(df)

    # Count businesses with websites
    website_yes = len(
        df[df["Website Status"] == "Yes"]
    )

    # Count businesses without websites
    website_no = len(
        df[df["Website Status"] == "No"]
    )

    # Find top 20 potential leads
    leads = df[
        df["Website Status"] == "No"
    ].head(20)

    st.divider()

    st.header("Business Overview")

    # Dashboard cards
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric(
            "Total Businesses",
            total_businesses
        )

    with col2:
        st.metric(
            "Have Website",
            website_yes
        )

    with col3:
        st.metric(
            "No Website Listed",
            website_no
        )

    with col4:
        st.metric(
            "Potential Leads",
            len(leads)
        )

    # Website analysis
    st.header("Website Availability Analysis")

    col1, col2 = st.columns(2)

    with col1:

        website_data = pd.DataFrame({
            "Website Status": [
                "Have Website",
                "No Website Listed"
            ],
            "Businesses": [
                website_yes,
                website_no
            ]
        })

        st.bar_chart(
            website_data.set_index("Website Status"),
            color="#399B75"
        )

    with col2:

        if total_businesses > 0:

            yes_percentage = (
                website_yes / total_businesses
            ) * 100

            no_percentage = (
                website_no / total_businesses
            ) * 100

            st.subheader("Website Statistics")

            st.write(
                f"Website available: {yes_percentage:.1f}%"
            )

            st.write(
                f"No website listed: {no_percentage:.1f}%"
            )

            st.progress(int(yes_percentage))

    # Category analysis
    st.header("Category-wise Business Analysis")

    category_data = df["Category"].value_counts()

    st.bar_chart(
        category_data,
        color="#69AD91"
    )

    # Business map
    st.header("Business Location Map")

    map_data = df[
        ["Latitude", "Longitude"]
    ].copy()

    map_data["Latitude"] = pd.to_numeric(
        map_data["Latitude"],
        errors="coerce"
    )

    map_data["Longitude"] = pd.to_numeric(
        map_data["Longitude"],
        errors="coerce"
    )

    map_data = map_data.dropna()

    if not map_data.empty:

        st.map(
            map_data,
            latitude="Latitude",
            longitude="Longitude",
            size=20
        )

    else:

        st.info("No location information available.")

    # Complete business directory
    st.header("Complete Business Directory")

    search = st.text_input(
        "Search by business name"
    )

    if search:

        filtered_data = df[
            df["Business Name"].str.contains(
                search,
                case=False,
                na=False
            )
        ]

    else:

        filtered_data = df

    st.dataframe(
        filtered_data,
        use_container_width=True,
        hide_index=True
    )

    # Top 20 leads
    st.header("Top 20 Potential Business Leads")

    st.write(
        "Businesses without a website listed in Google Places."
    )

    st.dataframe(
        leads[
            [
                "Business Name",
                "Category",
                "Address",
                "Phone",
                "Website Status"
            ]
        ],
        use_container_width=True,
        hide_index=True
    )

    # Download data
    st.header("Download Business Data")

    csv = df.to_csv(
        index=False
    ).encode("utf-8-sig")

    st.download_button(
        "Download Complete Business Data",
        csv,
        "jind_business_data.csv",
        "text/csv"
    )

    st.success(
        "Your business analysis is complete!"
    )

else:

    st.info(
        "Click 'Fetch Business Data' in the sidebar "
        "to start collecting information."
    )


# Footer
st.divider()

st.caption(
    "Jind Home Town Business Finder | "
    "Built using Python, Pandas and Streamlit"
)
