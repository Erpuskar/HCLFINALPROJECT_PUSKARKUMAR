import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

st.set_page_config(
    page_title="HR Attrition Dashboard",
    page_icon="📊",
    layout="wide"
)

# -------------------- DATA LOADING --------------------
@st.cache_data
def load_default_data():
    csv_path = Path(__file__).parent / "Cleaned_HR_Attrition_Dataset.csv"
    excel_path = Path(__file__).parent / "Employee_Attrition_Analysis_Master_Data.xlsx"

    if csv_path.exists():
        return pd.read_csv(csv_path)
    if excel_path.exists():
        return pd.read_excel(excel_path, sheet_name="Cleaned_Data_1470")
    return None

def normalize_data(df):
    df = df.copy()
    df.columns = [str(c).strip() for c in df.columns]

    # Standardize attrition flags if they are not already present.
    if "AttritionFlag" not in df.columns and "Attrition" in df.columns:
        df["AttritionFlag"] = (
            df["Attrition"].astype(str).str.strip().str.lower().map({"yes": 1, "no": 0})
        )
    if "ActiveFlag" not in df.columns and "AttritionFlag" in df.columns:
        df["ActiveFlag"] = 1 - pd.to_numeric(df["AttritionFlag"], errors="coerce")

    # Convert numeric fields where possible.
    numeric_candidates = [
        "Age", "MonthlyIncome", "YearsAtCompany", "TotalWorkingYears",
        "YearsInCurrentRole", "YearsSinceLastPromotion", "YearsWithCurrManager",
        "JobSatisfaction", "EnvironmentSatisfaction", "WorkLifeBalance",
        "DistanceFromHome", "PercentSalaryHike", "AttritionFlag", "ActiveFlag"
    ]
    for col in numeric_candidates:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    return df

df_default = load_default_data()
uploaded_file = st.sidebar.file_uploader(
    "Upload another HR dataset (CSV or Excel)", type=["csv", "xlsx"]
)

if uploaded_file is not None:
    if uploaded_file.name.lower().endswith(".csv"):
        raw_df = pd.read_csv(uploaded_file)
    else:
        raw_df = pd.read_excel(uploaded_file)
    df = normalize_data(raw_df)
    st.sidebar.success("Uploaded dataset loaded")
elif df_default is not None:
    df = normalize_data(df_default)
else:
    st.error("Dataset not found. Keep the CSV/XLSX file in the same folder as app.py.")
    st.stop()

if "AttritionFlag" not in df.columns:
    st.error("The dataset must contain an Attrition column with Yes/No values or AttritionFlag.")
    st.stop()

# -------------------- SIDEBAR FILTERS --------------------
st.sidebar.title("Dashboard Filters")

def add_filter(label, column):
    if column in df.columns:
        options = sorted(df[column].dropna().astype(str).unique().tolist())
        selected = st.sidebar.multiselect(label, options, default=options)
        return selected
    return None

department_filter = add_filter("Department", "Department")
gender_filter = add_filter("Gender", "Gender")
age_filter = add_filter("Age Group", "AgeGroup")
overtime_filter = add_filter("Overtime", "OverTime")
travel_filter = add_filter("Business Travel", "BusinessTravel")

filtered = df.copy()
for column, selected in [
    ("Department", department_filter),
    ("Gender", gender_filter),
    ("AgeGroup", age_filter),
    ("OverTime", overtime_filter),
    ("BusinessTravel", travel_filter),
]:
    if selected is not None:
        filtered = filtered[filtered[column].astype(str).isin(selected)]

# -------------------- HELPERS --------------------
def attrition_rate(data):
    if len(data) == 0:
        return 0
    return data["AttritionFlag"].mean() * 100

def chart_empty(message="No data available for the selected filters."):
    st.info(message)

st.title("📊 Employee Attrition Analytics")
st.caption("HR workforce overview | Attrition patterns | Employee experience")

total = len(filtered)
exits = int(filtered["AttritionFlag"].fillna(0).sum())
active = total - exits
rate = attrition_rate(filtered)
avg_age = filtered["Age"].mean() if "Age" in filtered.columns else None
avg_income = filtered["MonthlyIncome"].mean() if "MonthlyIncome" in filtered.columns else None

# -------------------- KPI CARDS --------------------
k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Total Employees", f"{total:,}")
k2.metric("Attrition / Exits", f"{exits:,}")
k3.metric("Active Employees", f"{active:,}")
k4.metric("Attrition Rate", f"{rate:.1f}%")
k5.metric("Average Age", f"{avg_age:.1f}" if pd.notna(avg_age) else "N/A")

st.divider()

# -------------------- OVERVIEW CHARTS --------------------
left, right = st.columns(2)

with left:
    st.subheader("Attrition by Department")
    if "Department" in filtered.columns:
        dept = filtered.groupby("Department", dropna=False).agg(
            Employees=("AttritionFlag", "size"),
            Exits=("AttritionFlag", "sum")
        ).reset_index()
        dept["Attrition Rate (%)"] = dept["Exits"] / dept["Employees"] * 100
        fig = px.bar(
            dept, x="Department", y="Attrition Rate (%)",
            color="Department", text_auto=".1f",
            hover_data=["Employees", "Exits"],
            title="Attrition rate by department"
        )
        fig.update_layout(showlegend=False, yaxis_title="Attrition rate (%)")
        st.plotly_chart(fig, use_container_width=True)
    else:
        chart_empty()

with right:
    st.subheader("Attrition Distribution")
    dist = pd.DataFrame({
        "Employee Status": ["Left", "Active"],
        "Employees": [exits, active]
    })
    fig = px.pie(dist, names="Employee Status", values="Employees", hole=0.55)
    fig.update_traces(textinfo="label+percent")
    st.plotly_chart(fig, use_container_width=True)

left, right = st.columns(2)

with left:
    st.subheader("Attrition by Age Group")
    if "AgeGroup" in filtered.columns:
        age = filtered.groupby("AgeGroup", dropna=False).agg(
            Employees=("AttritionFlag", "size"),
            Exits=("AttritionFlag", "sum")
        ).reset_index()
        age["Attrition Rate (%)"] = age["Exits"] / age["Employees"] * 100
        if "AgeGroupOrder" in filtered.columns:
            order = filtered[["AgeGroup", "AgeGroupOrder"]].drop_duplicates().sort_values("AgeGroupOrder")["AgeGroup"].tolist()
            age["AgeGroup"] = pd.Categorical(age["AgeGroup"], categories=order, ordered=True)
            age = age.sort_values("AgeGroup")
        fig = px.bar(age, x="AgeGroup", y="Attrition Rate (%)",
                     color="Attrition Rate (%)", text_auto=".1f",
                     hover_data=["Employees", "Exits"])
        st.plotly_chart(fig, use_container_width=True)
    else:
        chart_empty()

with right:
    st.subheader("Attrition by Overtime")
    if "OverTime" in filtered.columns:
        ot = filtered.groupby("OverTime", dropna=False).agg(
            Employees=("AttritionFlag", "size"),
            Exits=("AttritionFlag", "sum")
        ).reset_index()
        ot["Attrition Rate (%)"] = ot["Exits"] / ot["Employees"] * 100
        fig = px.bar(ot, x="OverTime", y="Attrition Rate (%)",
                     color="OverTime", text_auto=".1f",
                     hover_data=["Employees", "Exits"])
        fig.update_layout(showlegend=False)
        st.plotly_chart(fig, use_container_width=True)
    else:
        chart_empty()

st.divider()

# -------------------- JOB ROLE & TENURE --------------------
left, right = st.columns(2)

with left:
    st.subheader("Attrition by Job Role")
    if "JobRole" in filtered.columns:
        role = filtered.groupby("JobRole", dropna=False).agg(
            Employees=("AttritionFlag", "size"),
            Exits=("AttritionFlag", "sum")
        ).reset_index()
        role["Attrition Rate (%)"] = role["Exits"] / role["Employees"] * 100
        role = role.sort_values("Attrition Rate (%)", ascending=True)
        fig = px.bar(role, x="Attrition Rate (%)", y="JobRole", orientation="h",
                     color="Attrition Rate (%)", text_auto=".1f",
                     hover_data=["Employees", "Exits"])
        st.plotly_chart(fig, use_container_width=True)
    else:
        chart_empty()

with right:
    st.subheader("Attrition by Tenure Band")
    if "TenureBand" in filtered.columns:
        tenure = filtered.groupby("TenureBand", dropna=False).agg(
            Employees=("AttritionFlag", "size"),
            Exits=("AttritionFlag", "sum")
        ).reset_index()
        tenure["Attrition Rate (%)"] = tenure["Exits"] / tenure["Employees"] * 100
        if "TenureBandOrder" in filtered.columns:
            order = filtered[["TenureBand", "TenureBandOrder"]].drop_duplicates().sort_values("TenureBandOrder")["TenureBand"].tolist()
            tenure["TenureBand"] = pd.Categorical(tenure["TenureBand"], categories=order, ordered=True)
            tenure = tenure.sort_values("TenureBand")
        fig = px.bar(tenure, x="TenureBand", y="Attrition Rate (%)",
                     color="Attrition Rate (%)", text_auto=".1f",
                     hover_data=["Employees", "Exits"])
        st.plotly_chart(fig, use_container_width=True)
    else:
        chart_empty()

# -------------------- EMPLOYEE EXPERIENCE --------------------
st.divider()
st.subheader("Employee Experience Indicators")
experience_cols = [c for c in ["JobSatisfaction", "EnvironmentSatisfaction", "WorkLifeBalance"] if c in filtered.columns]

if experience_cols:
    experience = filtered.groupby("Attrition", dropna=False)[experience_cols].mean().reset_index() if "Attrition" in filtered.columns else filtered.groupby("AttritionFlag")[experience_cols].mean().reset_index()
    id_col = "Attrition" if "Attrition" in experience.columns else "AttritionFlag"
    experience_long = experience.melt(id_vars=id_col, var_name="Indicator", value_name="Average Score")
    fig = px.bar(experience_long, x="Indicator", y="Average Score", color=id_col,
                 barmode="group", text_auto=".2f")
    fig.update_layout(yaxis_title="Average score")
    st.plotly_chart(fig, use_container_width=True)
else:
    chart_empty("Satisfaction columns were not found in this dataset.")

# -------------------- INCOME ANALYSIS --------------------
left, right = st.columns(2)
with left:
    st.subheader("Monthly Income Distribution")
    if "MonthlyIncome" in filtered.columns:
        fig = px.histogram(filtered, x="MonthlyIncome", color="Attrition",
                           nbins=30, barmode="overlay", opacity=0.7)
        st.plotly_chart(fig, use_container_width=True)
    else:
        chart_empty()

with right:
    st.subheader("Average Monthly Income by Attrition")
    if "MonthlyIncome" in filtered.columns:
        income = filtered.groupby("AttritionFlag")["MonthlyIncome"].mean().reset_index()
        income["Employee Status"] = income["AttritionFlag"].map({0: "Active", 1: "Left"})
        fig = px.bar(income, x="Employee Status", y="MonthlyIncome",
                     color="Employee Status", text_auto=".0f")
        fig.update_layout(showlegend=False, yaxis_title="Average monthly income")
        st.plotly_chart(fig, use_container_width=True)
    else:
        chart_empty()

# -------------------- DETAIL TABLE --------------------
st.divider()
st.subheader("Employee Data")
search = st.text_input("Search employee / department / job role")
table = filtered.copy()
if search:
    text_cols = table.select_dtypes(include=["object"]).columns
    mask = table[text_cols].astype(str).apply(
        lambda col: col.str.contains(search, case=False, na=False)
    ).any(axis=1)
    table = table[mask]

preferred_cols = [
    "EmployeeNumber", "Age", "Gender", "Department", "JobRole",
    "MonthlyIncome", "YearsAtCompany", "OverTime", "Attrition"
]
display_cols = [c for c in preferred_cols if c in table.columns]
if not display_cols:
    display_cols = table.columns.tolist()
st.dataframe(table[display_cols], use_container_width=True, hide_index=True)

csv_bytes = filtered.to_csv(index=False).encode("utf-8")
st.download_button(
    "⬇️ Download filtered data as CSV",
    data=csv_bytes,
    file_name="filtered_hr_attrition_data.csv",
    mime="text/csv"
)

st.caption("Note: Attrition rate = employees who left ÷ total employees in the selected data × 100.")
