import streamlit as st
import pandas as pd
from database import JobDatabase
from datetime import datetime

st.set_page_config(page_title="UAE Tech Job Aggregator", layout="wide")

@st.cache_data
def load_all_jobs():
    db = JobDatabase()
    df = db.fetch_jobs()
    db.close()
    if df.empty:
        return pd.DataFrame()

    # Ensure timestamp is datetime
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    return df


def filter_jobs(df, location=None, skills=None, sources=None, job_types=None, start_date=None, end_date=None):
    if df.empty:
        return df

    out = df.copy()

    if location and location != "All":
        out = out[out['location'].str.contains(location, na=False)]

    if skills:
        def has_skill(job_skills):
            return any(s in job_skills for s in skills)
        out = out[out['skills'].apply(has_skill)]

    if sources:
        out = out[out['source'].isin(sources)]

    if job_types:
        out = out[out['job_type'].isin(job_types)]

    if start_date:
        out = out[out['timestamp'] >= pd.to_datetime(start_date)]
    if end_date:
        # include the whole end day
        out = out[out['timestamp'] <= pd.to_datetime(end_date) + pd.Timedelta(days=1) - pd.Timedelta(seconds=1)]

    return out


def main():
    st.title("JobHuntingSucks 🧑‍💻💢")
    st.markdown("Just another UAE tech job aggregator. Scrapes jobs from Indeed, LinkedIn, and more to deduce insights on skills needed in the industry.")

    df_all = load_all_jobs()

    # Prepare sidebar filter options
    st.sidebar.header("Filters")

    if df_all.empty:
        st.sidebar.info("No jobs in the database. Run the scraper first.")
        st.info("No jobs found. Run the scraper to populate the database and try again.")
        return

    locations = ["All"] + sorted(df_all['location'].dropna().unique().tolist())
    sources = sorted(df_all['source'].dropna().unique().tolist())
    job_types = sorted(df_all['job_type'].dropna().unique().tolist())

    # flatten skills
    all_skills = sorted({s for skills in df_all['skills'] for s in (skills or [])})

    selected_location = st.sidebar.selectbox("Location", locations)
    selected_skills = st.sidebar.multiselect("Required Skills", all_skills)
    selected_sources = st.sidebar.multiselect("Sources", sources, default=sources)
    selected_job_types = st.sidebar.multiselect("Job Types", job_types, default=job_types)

    # Date range
    min_date = df_all['timestamp'].min().date()
    max_date = df_all['timestamp'].max().date()
    start_date, end_date = st.sidebar.date_input("Date range (scraped)", value=(min_date, max_date), min_value=min_date, max_value=max_date)

    # Filter
    df = filter_jobs(df_all, location=selected_location, skills=selected_skills, sources=selected_sources, job_types=selected_job_types, start_date=start_date, end_date=end_date)

    # Export options
    st.sidebar.markdown("---")
    export_choice = st.sidebar.selectbox("CSV Export", ["Export filtered jobs", "Export all jobs"])
    if st.sidebar.button("Download CSV"):
        if export_choice == "Export all jobs":
            csv_df = df_all.copy()
        else:
            csv_df = df.copy()

        # Serialize skills as comma-separated string for CSV
        csv_df = csv_df.copy()
        csv_df['skills'] = csv_df['skills'].apply(lambda x: ", ".join(x) if isinstance(x, list) else x)
        csv = csv_df.to_csv(index=False)
        st.sidebar.download_button("Download CSV file", data=csv, file_name="jobs_export.csv", mime="text/csv")

    # Metrics
    st.metric("Jobs Found", len(df))

    # Charts
    if not df.empty:
        st.subheader("Insights:")

        # Top Skills
        all_found_skills = []
        for skills_list in df['skills']:
            all_found_skills.extend(skills_list or [])

        if all_found_skills:
            skills_counts = pd.Series(all_found_skills).value_counts().reset_index()
            skills_counts.columns = ['Skill', 'Count']
            st.write("### Top Required Skills & Languages")
            st.bar_chart(skills_counts.set_index('Skill'))

        # Jobs by Source
        st.write("### Jobs by Source")
        source_counts = df['source'].value_counts()
        st.bar_chart(source_counts)

        st.divider()

    # Display Jobs
    st.subheader("Job Listings:")
    if not df.empty:
        for index, row in df.iterrows():
            with st.container():
                col1, col2 = st.columns([3, 1])

                with col1:
                    title = row['title'] or "(No title)"
                    url = row['url'] or ""
                    st.subheader(f"[{title}]({url})")
                    st.caption(f"{row.get('company', '')} • {row.get('location', '')} • {row.get('source', '')}")

                    # Show skills as tags
                    if row['skills']:
                        st.write("Skills: " + ", ".join([f"`{s}`" for s in row['skills']]))

                    with st.expander("See Description"):
                        desc = row['description'] or ""
                        st.text(desc[:1000] + "..." if len(desc) > 1000 else desc)

                with col2:
                    ts = row['timestamp']
                    if pd.notna(ts):
                        st.write(f"Scraped: {ts}")
                    else:
                        st.write("Scraped: n/a")

                st.divider()
    else:
        st.info("No jobs found matching your criteria.")

if __name__ == "__main__":
    main()
