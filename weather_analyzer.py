import openmeteo_requests

import pandas as pd
import requests_cache
from retry_requests import retry
from datetime import datetime, timedelta

# Setup the Open-Meteo API client with cache and retry on error
cache_session = requests_cache.CachedSession('.cache', expire_after = -1)
retry_session = retry(cache_session, retries = 5, backoff_factor = 0.2)
openmeteo = openmeteo_requests.Client(session = retry_session)

# Make sure all required weather variables are listed here
# The order of variables in hourly or daily is important to assign them correctly below
url = "https://archive-api.open-meteo.com/v1/archive"
params = {
	"latitude": -1.2833,
	"longitude": 36.8167,
	"start_date": "2020-01-01",
	"end_date": datetime.now().strftime("%Y-%m-%d"),
	"daily": ["temperature_2m_mean", "temperature_2m_max", "temperature_2m_min", "wind_speed_10m_max", "rain_sum", "precipitation_sum", "precipitation_hours"],
	"hourly": ["temperature_2m", "rain", "wind_speed_10m", "precipitation"],
	"timezone": "auto",
	"utm_source": "chatgpt.com",
}
responses = openmeteo.weather_api(url, params = params)

# Process first location. Add a for-loop for multiple locations or weather models
response = responses[0]
print(f"Coordinates: {response.Latitude()}°N {response.Longitude()}°E")
print(f"Elevation: {response.Elevation()} m asl")
print(f"Timezone: {response.Timezone()}{response.TimezoneAbbreviation()}")
print(f"Timezone difference to GMT+0: {response.UtcOffsetSeconds()}s")

# Process hourly data. The order of variables needs to be the same as requested.
hourly = response.Hourly()
hourly_temperature_2m = hourly.Variables(0).ValuesAsNumpy()
hourly_rain = hourly.Variables(1).ValuesAsNumpy()
hourly_wind_speed_10m = hourly.Variables(2).ValuesAsNumpy()
hourly_precipitation = hourly.Variables(3).ValuesAsNumpy()

hourly_data = {
	"date": pd.date_range(
		start = pd.to_datetime(hourly.Time(), unit = "s", utc = True),
		end =  pd.to_datetime(hourly.TimeEnd(), unit = "s", utc = True),
		freq = pd.Timedelta(seconds = hourly.Interval()),
		inclusive = "left"
	).tz_convert(response.Timezone().decode())
}

hourly_data["temperature_2m"] = hourly_temperature_2m
hourly_data["rain"] = hourly_rain
hourly_data["wind_speed_10m"] = hourly_wind_speed_10m
hourly_data["precipitation"] = hourly_precipitation

hourly_dataframe = pd.DataFrame(data = hourly_data)
print("\nHourly data\n", hourly_dataframe)

# Process daily data. The order of variables needs to be the same as requested.
daily = response.Daily()
daily_temperature_2m_mean = daily.Variables(0).ValuesAsNumpy()
daily_temperature_2m_max = daily.Variables(1).ValuesAsNumpy()
daily_temperature_2m_min = daily.Variables(2).ValuesAsNumpy()
daily_wind_speed_10m_max = daily.Variables(3).ValuesAsNumpy()
daily_rain_sum = daily.Variables(4).ValuesAsNumpy()
daily_precipitation_sum = daily.Variables(5).ValuesAsNumpy()
daily_precipitation_hours = daily.Variables(6).ValuesAsNumpy()

daily_data = {
	"date": pd.date_range(
		start = pd.to_datetime(daily.Time(), unit = "s", utc = True),
		end =  pd.to_datetime(daily.TimeEnd(), unit = "s", utc = True),
		freq = pd.Timedelta(seconds = daily.Interval()),
		inclusive = "left"
	).tz_convert(response.Timezone().decode())
}

daily_data["temperature_2m_mean"] = daily_temperature_2m_mean
daily_data["temperature_2m_max"] = daily_temperature_2m_max
daily_data["temperature_2m_min"] = daily_temperature_2m_min
daily_data["wind_speed_10m_max"] = daily_wind_speed_10m_max
daily_data["rain_sum"] = daily_rain_sum
daily_data["precipitation_sum"] = daily_precipitation_sum
daily_data["precipitation_hours"] = daily_precipitation_hours

daily_dataframe = pd.DataFrame(data = daily_data)

# print the number of rows and columns
print(daily_dataframe.shape)

#print the first 10 rows and last 10 rows of the dataframe
print(daily_dataframe.head(10))
print(daily_dataframe.tail(10))

# Save the dataframes to CSV files
daily_dataframe.to_csv("daily_weather_data.csv", index = False)
print("CSV file saved successfully as daily_weather_data.csv") 

# load the save dataset
daily_dataframe = pd.read_csv("daily_weather_data.csv")

# inspect the dataset
print("\nDataset dimensions:")
print(daily_dataframe.shape)
print("\nColumn names:")
print(daily_dataframe.columns.tolist())
print("\nData types")
print(daily_dataframe.dtypes)
print("\nMissing values per column:")
print(daily_dataframe.isnull().sum())

# convert the date column to datetime format
daily_dataframe["date"] = pd.to_datetime(daily_dataframe["date"],errors = "coerce")
print("\nDate column data type:")
print(daily_dataframe["date"].dtype)
print("\nDate range:")
print(daily_dataframe["date"].min(), "to", daily_dataframe["date"].max())

# Check for duplicate rows in the dataset
print("\nNumber of duplicate rows in the dataset:")
print(daily_dataframe.duplicated().sum())

# Check for duplicate dates in the dataset
print("\nNumber of duplicate dates in the dataset:")
print(daily_dataframe["date"].duplicated().sum())


# Check for impossible temperature relationships
invalid_temperatures = daily_dataframe[
    (daily_dataframe["temperature_2m_min"] >
     daily_dataframe["temperature_2m_max"]) |
    (daily_dataframe["temperature_2m_mean"] >
     daily_dataframe["temperature_2m_max"]) |
    (daily_dataframe["temperature_2m_mean"] <
     daily_dataframe["temperature_2m_min"])
]

print("\nRows with invalid temperature relationships:")
print(len(invalid_temperatures))

# Check for negative rainfall
negative_rainfall = daily_dataframe[
    (daily_dataframe["rain_sum"] < 0) |
    (daily_dataframe["precipitation_sum"] < 0)
]

print("\nRows with negative rainfall values:")
print(len(negative_rainfall))


# Summary of weather measurements
print("\nWeather statistics:")
print(daily_dataframe.describe())

# Check for unusually high or low temperatures
print("\nTemperatures outside our review range:")
unusual_temperatures = daily_dataframe[
    (daily_dataframe["temperature_2m_min"] < 0) |
    (daily_dataframe["temperature_2m_max"] > 40)
]

print(unusual_temperatures[
    ["date", "temperature_2m_min", "temperature_2m_max"]
])



# Save the validated dataset
daily_dataframe.to_csv("daily_weather_data_cleaned.csv", index=False)

print("\nValidated dataset saved successfully!")



# VISUALIZATION 1: Daily Temperature Trends
import matplotlib.pyplot as plt
import numpy as np


# Load the cleaned weather dataset
weather_data = pd.read_csv("daily_weather_data_cleaned.csv")

daily_dataframe["date"] = pd.to_datetime(daily_dataframe["date"])

# Create the figure
plt.figure(figsize=(12, 6))

# Plot daily average temperature
plt.plot(
    weather_data["date"],
    weather_data["temperature_2m_mean"],
    label="Average Daily Temperature"
)

# Add chart details
plt.title("Daily Average Temperature in Nairobi")
plt.xlabel("Date")
plt.ylabel("Temperature (°C)")
plt.legend()
plt.grid(True)

# Display the chart
plt.tight_layout()


plt.savefig("nairobi_temperature_trend.png", dpi=300)
print("Temperature chart saved successfully!")





# VISUALIZATION 2: Monthly Rainfall Patterns


# Extract the year and month from each date
daily_dataframe["year"] = daily_dataframe["date"].dt.year
daily_dataframe["month"] =  daily_dataframe["date"].dt.month

# Calculate total monthly rainfall
monthly_rainfall = (
     daily_dataframe
    .groupby(["year", "month"])["rain_sum"]
    .sum()
    .reset_index()
)

print(monthly_rainfall.head())

# Create the figure
plt.figure(figsize=(14, 6))

# Create a bar chart
plt.bar(
    monthly_rainfall["year"].astype(str) + "-" +
    monthly_rainfall["month"].astype(str).str.zfill(2),
    monthly_rainfall["rain_sum"]
)

# Add chart details
plt.title("Monthly Rainfall in Nairobi (2020–Present)")
plt.xlabel("Year and Month")
plt.ylabel("Total Rainfall (mm)")

# Format the chart
plt.xticks(rotation=90)
plt.grid(axis="y", alpha=0.3)
plt.tight_layout()

print("Displaying rainfall graph...")

# Save the chart
plt.savefig("nairobi_monthly_rainfall.png", dpi=300)


# VISUALIZATION 3: Monthly Average Maximum Wind Speed

# Extract year and month if you have not already done so
daily_dataframe["year"] = daily_dataframe["date"].dt.year
daily_dataframe["month"] = daily_dataframe["date"].dt.month

# Calculate monthly average of daily maximum wind speeds
monthly_wind = (
    daily_dataframe
    .groupby(["year", "month"])["wind_speed_10m_max"]
    .mean()
    .reset_index()
)

# Create labels for the x-axis
wind_labels = (
    monthly_wind["year"].astype(str) + "-" +
    monthly_wind["month"].astype(str).str.zfill(2)
)

# Create the bar chart
plt.figure(figsize=(14, 6))

plt.bar(wind_labels, monthly_wind["wind_speed_10m_max"])

# Add chart details
plt.title("Monthly Average Daily Maximum Wind Speed in Nairobi")
plt.xlabel("Year and Month")
plt.ylabel("Wind Speed (km/h)")
plt.xticks(rotation=90)
plt.grid(axis="y", alpha=0.3)
plt.tight_layout()

# Save and display the chart
plt.savefig("nairobi_monthly_wind_speed.png", dpi=300)

print("Wind speed chart saved successfully!")



# VISUALIZATION 4: Monthly Temperature Comparison

# Calculate monthly average temperatures
monthly_temperature = (
    daily_dataframe
    .groupby(["year", "month"])[
        [
            "temperature_2m_min",
            "temperature_2m_mean",
            "temperature_2m_max"
        ]
    ]
    .mean()
    .reset_index()
)

# Create labels for the x-axis
temperature_labels = (
    monthly_temperature["year"].astype(str) + "-" +
    monthly_temperature["month"].astype(str).str.zfill(2)
)

# Create the line graph
plt.figure(figsize=(14, 6))

plt.plot(
    temperature_labels,
    monthly_temperature["temperature_2m_min"],
    label="Average Minimum Temperature",
    marker="o"
)

plt.plot(
    temperature_labels,
    monthly_temperature["temperature_2m_mean"],
    label="Average Mean Temperature",
    marker="o"
)

plt.plot(
    temperature_labels,
    monthly_temperature["temperature_2m_max"],
    label="Average Maximum Temperature",
    marker="o"
)

# Add chart details
plt.title("Monthly Temperature Comparison in Nairobi (2020–Present)")
plt.xlabel("Year and Month")
plt.ylabel("Temperature (°C)")
plt.xticks(rotation=90)
plt.legend()
plt.grid(True, alpha=0.3)
plt.tight_layout()

# Save and display
plt.savefig("nairobi_monthly_temperature_comparison.png", dpi=300)

print("Monthly temperature comparison chart saved successfully!")


# VISUALIZATION 5: Rainfall vs. Temperature

# Calculate monthly rainfall and average temperature
monthly_weather = (
    daily_dataframe
    .groupby(["year", "month"])
    .agg(
        total_rainfall=("rain_sum", "sum"),
        average_temperature=("temperature_2m_mean", "mean")
    )
    .reset_index()
)

# Create the scatter plot
plt.figure(figsize=(10, 6))

plt.scatter(
    monthly_weather["total_rainfall"],
    monthly_weather["average_temperature"],
    alpha=0.7
)

# Add chart details
plt.title("Monthly Rainfall vs. Average Temperature in Nairobi")
plt.xlabel("Total Monthly Rainfall (mm)")
plt.ylabel("Average Monthly Temperature (°C)")
plt.grid(True, alpha=0.3)
plt.tight_layout()

# Save and display the chart
plt.savefig("nairobi_rainfall_vs_temperature.png", dpi=300)

print("Rainfall vs. temperature chart saved successfully!")

# Calculate the correlation
correlation = monthly_weather[
    ["total_rainfall", "average_temperature"]
].corr().iloc[0, 1]

print(f"Rainfall-temperature correlation: {correlation:.3f}")




# VISUALIZATION 6: Wettest Months in Nairobi

# Calculate average rainfall for each calendar month across all years
average_monthly_rainfall = (
    daily_dataframe
    .groupby("month")["rain_sum"]
    .sum()
    .div(
        daily_dataframe.groupby("month")["date"].count()
    )
    .mul(30.4375)
    .reset_index(name="average_monthly_rainfall")
)

# Sort months from wettest to driest
average_monthly_rainfall = average_monthly_rainfall.sort_values(
    "average_monthly_rainfall",
    ascending=False
)

# Map month numbers to month names
month_names = {
    1: "January", 2: "February", 3: "March",
    4: "April", 5: "May", 6: "June",
    7: "July", 8: "August", 9: "September",
    10: "October", 11: "November", 12: "December"
}

average_monthly_rainfall["month_name"] = (
    average_monthly_rainfall["month"].map(month_names)
)

# Create the bar chart
plt.figure(figsize=(12, 6))

plt.bar(
    average_monthly_rainfall["month_name"],
    average_monthly_rainfall["average_monthly_rainfall"]
)

plt.title("Average Monthly Rainfall in Nairobi")
plt.xlabel("Month")
plt.ylabel("Estimated Average Rainfall (mm per month)")
plt.xticks(rotation=45)
plt.grid(axis="y", alpha=0.3)
plt.tight_layout()

# Save and display
plt.savefig("nairobi_wettest_months.png", dpi=300)

# Display the ranking
print("\nRainfall ranking, wettest to driest:")
print(
    average_monthly_rainfall[
        ["month_name", "average_monthly_rainfall"]
    ].round(2).to_string(index=False)
)

print("\nWettest-month chart saved successfully!")


# VISUALIZATION 7: Hottest and Coldest Days in Nairobi

# Find the 10 hottest days based on daily mean temperature
hottest_days = daily_dataframe.nlargest(
    10, "temperature_2m_mean"
).sort_values("temperature_2m_mean")

# Find the 10 coldest days based on daily mean temperature
coldest_days = daily_dataframe.nsmallest(
    10, "temperature_2m_mean"
).sort_values("temperature_2m_mean", ascending=False)

# Create two side-by-side charts
fig, axes = plt.subplots(1, 2, figsize=(15, 7))

# Coldest days
axes[0].barh(
    coldest_days["date"].dt.strftime("%Y-%m-%d"),
    coldest_days["temperature_2m_mean"]
)

axes[0].set_title("10 Coldest Days in Nairobi")
axes[0].set_xlabel("Mean Temperature (°C)")
axes[0].set_ylabel("Date")
axes[0].grid(axis="x", alpha=0.3)

# Hottest days
axes[1].barh(
    hottest_days["date"].dt.strftime("%Y-%m-%d"),
    hottest_days["temperature_2m_mean"]
)

axes[1].set_title("10 Hottest Days in Nairobi")
axes[1].set_xlabel("Mean Temperature (°C)")
axes[1].set_ylabel("Date")
axes[1].grid(axis="x", alpha=0.3)

fig.suptitle("Nairobi Daily Temperature Extremes (2020–Present)")
plt.tight_layout()

# Save and display
plt.savefig("nairobi_temperature_extremes.png", dpi=300)

# Print the actual records
print("\n10 Hottest Days:")
print(
    hottest_days[["date", "temperature_2m_mean"]]
    .sort_values("temperature_2m_mean", ascending=False)
    .to_string(index=False)
)

print("\n10 Coldest Days:")
print(
    coldest_days[["date", "temperature_2m_mean"]]
    .sort_values("temperature_2m_mean")
    .to_string(index=False)
)

print("\nTemperature extremes chart saved successfully!")



# VISUALIZATION 8: Daily Rainfall Distribution

# Remove missing rainfall values
rainfall_data = daily_dataframe["rain_sum"].dropna()

# Separate dry days from days with measurable rainfall
dry_days = (rainfall_data == 0).sum()
rainy_days = (rainfall_data > 0).sum()

# Create two charts
fig, axes = plt.subplots(1, 2, figsize=(14, 6))

# Chart 1: Distribution of rainfall on rainy days
axes[0].hist(
    rainfall_data[rainfall_data > 0],
    bins=30,
    edgecolor="black"
)

axes[0].set_title("Distribution of Rainfall on Rainy Days")
axes[0].set_xlabel("Daily Rainfall (mm)")
axes[0].set_ylabel("Number of Days")
axes[0].grid(axis="y", alpha=0.3)

# Chart 2: Dry days versus rainy days
axes[1].bar(
    ["Dry Days", "Rainy Days"],
    [dry_days, rainy_days]
)

axes[1].set_title("Dry Days vs. Rainy Days")
axes[1].set_ylabel("Number of Days")
axes[1].grid(axis="y", alpha=0.3)

plt.suptitle("Nairobi Daily Rainfall Distribution (2020–Present)")
plt.tight_layout()

# Save and display
plt.savefig("nairobi_rainfall_distribution.png", dpi=300)


# Print summary statistics
print("\nRainfall Distribution Summary")
print(f"Days with no recorded rainfall: {dry_days}")
print(f"Days with recorded rainfall: {rainy_days}")
print(f"Percentage of rainy days: {rainy_days / len(rainfall_data) * 100:.2f}%")
print(f"Average rainfall per day: {rainfall_data.mean():.2f} mm")
print(f"Maximum daily rainfall: {rainfall_data.max():.2f} mm")

print("\nRainfall distribution chart saved successfully!")


# VISUALIZATION 9: Monthly Temperature Heatma
# Calculate average temperature for each month of each year
monthly_temperature = daily_dataframe.pivot_table(
    index="year",
    columns="month",
    values="temperature_2m_mean",
    aggfunc="mean"
)

# Arrange months from January to December
monthly_temperature = monthly_temperature.reindex(columns=range(1, 13))
# Ensure np is imported or replace np.arange with range

# Create the heatmap
plt.figure(figsize=(14, 7))

plt.imshow(
    monthly_temperature,
    aspect="auto",
    cmap="coolwarm",
    interpolation="nearest"
)

plt.colorbar(label="Average Temperature (°C)")

plt.xticks(
    ticks=np.arange(12),
    labels=[
        "Jan", "Feb", "Mar", "Apr", "May", "Jun",
        "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"
    ]
)

plt.yticks(
    ticks=np.arange(len(monthly_temperature.index)),
    labels=monthly_temperature.index
)

plt.title("Nairobi Monthly Average Temperature Heatmap")
plt.xlabel("Month")
plt.ylabel("Year")

plt.tight_layout()
plt.savefig("nairobi_monthly_temperature_heatmap.png", dpi=300)

print("Monthly temperature heatmap saved successfully!")


# VISUALIZATION 10: Yearly Temperature Comparison

# Calculate annual average temperatures
yearly_temperature = daily_dataframe.groupby("year").agg(
    average_temperature=("temperature_2m_mean", "mean"),
    average_maximum_temperature=("temperature_2m_max", "mean"),
    average_minimum_temperature=("temperature_2m_min", "mean")
)

# Create the chart
plt.figure(figsize=(12, 6))

plt.plot(
    yearly_temperature.index,
    yearly_temperature["average_temperature"],
    marker="o",
    label="Average Daily Mean Temperature"
)

plt.plot(
    yearly_temperature.index,
    yearly_temperature["average_maximum_temperature"],
    marker="o",
    label="Average Daily Maximum Temperature"
)

plt.plot(
    yearly_temperature.index,
    yearly_temperature["average_minimum_temperature"],
    marker="o",
    label="Average Daily Minimum Temperature"
)

plt.title("Nairobi Yearly Temperature Comparison")
plt.xlabel("Year")
plt.ylabel("Temperature (°C)")
plt.xticks(yearly_temperature.index, rotation=45)
plt.legend()
plt.grid(alpha=0.3)

plt.tight_layout()
plt.savefig("nairobi_yearly_temperature_comparison.png", dpi=300)

print("\nYearly Temperature Summary")
print(yearly_temperature.round(2))

print("\nYearly temperature comparison saved successfully!")


# VISUALIZATION 11: Yearly Rainfall Comparison

# Calculate total rainfall for each year
yearly_rainfall = daily_dataframe.groupby("year")["rain_sum"].sum()

# Create the bar chart
plt.figure(figsize=(12, 6))

bars = plt.bar(
    yearly_rainfall.index.astype(str),
    yearly_rainfall.values
)

plt.title("Nairobi Total Annual Rainfall")
plt.xlabel("Year")
plt.ylabel("Total Rainfall (mm)")
plt.xticks(rotation=45)
plt.grid(axis="y", alpha=0.3)

# Display rainfall values above the bars
for bar in bars:
    height = bar.get_height()

    plt.text(
        bar.get_x() + bar.get_width() / 2,
        height,
        f"{height:,.0f}",
        ha="center",
        va="bottom",
        fontsize=8
    )

plt.tight_layout()
plt.savefig("nairobi_yearly_rainfall_comparison.png", dpi=300)

print("\nYearly Rainfall Summary")
print(yearly_rainfall.round(2))

print("\nYearly rainfall comparison saved successfully!")


# VISUALIZATION 12: Daily Maximum Wind Speed Distribution

# Remove missing wind speed values
wind_data = daily_dataframe["wind_speed_10m_max"].dropna()

# Create the histogram
plt.figure(figsize=(12, 6))

plt.hist(
    wind_data,
    bins=30,
    edgecolor="black"
)

plt.title("Distribution of Daily Maximum Wind Speed in Nairobi")
plt.xlabel("Daily Maximum Wind Speed (km/h)")
plt.ylabel("Number of Days")
plt.grid(axis="y", alpha=0.3)

plt.tight_layout()
plt.savefig("nairobi_wind_speed_distribution.png", dpi=300)


# Print summary statistics
print("\nWind Speed Distribution Summary")
print(f"Number of recorded days: {len(wind_data)}")
print(f"Average daily maximum wind speed: {wind_data.mean():.2f} km/h")
print(f"Median daily maximum wind speed: {wind_data.median():.2f} km/h")
print(f"Highest recorded daily maximum wind speed: {wind_data.max():.2f} km/h")
print(f"Lowest recorded daily maximum wind speed: {wind_data.min():.2f} km/h")

print("\nWind speed distribution saved successfully!")



# ================================================================
# KENYA WEATHER ANALYZER
# EXPLORATORY DATA ANALYSIS (EDA)
# Location: Nairobi, Kenya
# Data source: Open-Meteo Historical Weather API
# ================================================================

import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# ================================================================
# 1. CONFIGURATION
# ================================================================

DATA_FILE = "daily_weather_data_cleaned.csv"
OUTPUT_FOLDER = "weather_eda_outputs"

os.makedirs(OUTPUT_FOLDER, exist_ok=True)

print("=" * 70)
print("KENYA WEATHER ANALYZER: EXPLORATORY DATA ANALYSIS")
print("=" * 70)


# ================================================================
# 2. LOAD AND PREPARE THE DATASET
# ================================================================

print("\n1. LOADING AND PREPARING DATA")
print("-" * 70)

if not os.path.exists(DATA_FILE):
    raise FileNotFoundError(
        f"Could not find '{DATA_FILE}'. "
        "Place this script in your project folder alongside the CSV."
    )

weather_data = pd.read_csv(DATA_FILE)

required_columns = [
    "date",
    "temperature_2m_mean",
    "temperature_2m_max",
    "temperature_2m_min",
    "wind_speed_10m_max",
    "rain_sum",
    "precipitation_sum",
    "precipitation_hours"
]

missing_columns = [
    column for column in required_columns
    if column not in weather_data.columns
]

if missing_columns:
    raise ValueError(
        f"The dataset is missing these required columns: {missing_columns}"
    )

# Convert dates and measurements to appropriate data types
weather_data["date"] = pd.to_datetime(
    weather_data["date"], errors="coerce"
)

numeric_columns = [
    "temperature_2m_mean",
    "temperature_2m_max",
    "temperature_2m_min",
    "wind_speed_10m_max",
    "rain_sum",
    "precipitation_sum",
    "precipitation_hours"
]

for column in numeric_columns:
    weather_data[column] = pd.to_numeric(
        weather_data[column], errors="coerce"
    )

# Remove rows with invalid dates
weather_data = weather_data.dropna(subset=["date"])

# Sort chronologically
weather_data = weather_data.sort_values("date").reset_index(drop=True)

# Check for duplicate dates
duplicate_dates = weather_data["date"].duplicated().sum()

print(f"Dataset rows: {weather_data.shape[0]}")
print(f"Dataset columns: {weather_data.shape[1]}")
print(f"First date: {weather_data['date'].min().date()}")
print(f"Last date: {weather_data['date'].max().date()}")
print(f"Duplicate dates found: {duplicate_dates}")

# Remove duplicate dates if any exist, keeping the first occurrence
if duplicate_dates > 0:
    weather_data = weather_data.drop_duplicates(
        subset=["date"], keep="first"
    ).reset_index(drop=True)

# Save the prepared analysis dataset
weather_data.to_csv(
    os.path.join(OUTPUT_FOLDER, "eda_prepared_data.csv"),
    index=False
)

print("Dataset successfully prepared.")


# ================================================================
# 3. DATA QUALITY ASSESSMENT
# ================================================================

print("\n\n2. DATA QUALITY ASSESSMENT")
print("-" * 70)

print("\nMissing values per column:")
print(weather_data[required_columns].isnull().sum())

print("\nDescriptive statistics:")
print(weather_data[numeric_columns].describe().round(2))

# Identify invalid temperature relationships
invalid_temperatures = weather_data[
    (
        weather_data["temperature_2m_min"]
        > weather_data["temperature_2m_max"]
    )
    |
    (
        weather_data["temperature_2m_mean"]
        > weather_data["temperature_2m_max"]
    )
    |
    (
        weather_data["temperature_2m_mean"]
        < weather_data["temperature_2m_min"]
    )
]

print(
    "\nRows with invalid temperature relationships:",
    len(invalid_temperatures)
)

# Identify negative rainfall measurements
negative_rainfall = weather_data[
    (weather_data["rain_sum"] < 0)
    | (weather_data["precipitation_sum"] < 0)
]

print("Rows with negative rainfall:", len(negative_rainfall))

# Save quality assessment results
quality_report = pd.DataFrame({
    "Missing Values": weather_data[required_columns].isnull().sum(),
    "Data Type": weather_data[required_columns].dtypes.astype(str)
})

quality_report.to_csv(
    os.path.join(OUTPUT_FOLDER, "data_quality_report.csv")
)


# ================================================================
# 4. CREATE DATE-BASED FEATURES
# ================================================================

print("\n\n3. CREATING DATE FEATURES")
print("-" * 70)

weather_data["year"] = weather_data["date"].dt.year
weather_data["month"] = weather_data["date"].dt.month
weather_data["month_name"] = weather_data["date"].dt.month_name()
weather_data["day_of_year"] = weather_data["date"].dt.dayofyear

print("Created year, month, month name, and day-of-year features.")


# ================================================================
# 5. OVERALL TEMPERATURE ANALYSIS
# ================================================================

print("\n\n4. OVERALL TEMPERATURE ANALYSIS")
print("-" * 70)

temperature_mean = weather_data["temperature_2m_mean"]

temperature_max = weather_data["temperature_2m_max"]

temperature_min = weather_data["temperature_2m_min"]

print(
    f"Average daily mean temperature: "
    f"{temperature_mean.mean():.2f} °C"
)

print(
    f"Highest daily maximum temperature: "
    f"{temperature_max.max():.2f} °C"
)

print(
    f"Lowest daily minimum temperature: "
    f"{temperature_min.min():.2f} °C"
)

print(
    f"Average daily maximum temperature: "
    f"{temperature_max.mean():.2f} °C"
)

print(
    f"Average daily minimum temperature: "
    f"{temperature_min.mean():.2f} °C"
)

print(
    f"Median daily mean temperature: "
    f"{temperature_mean.median():.2f} °C"
)

print(
    f"Standard deviation of daily mean temperature: "
    f"{temperature_mean.std():.2f} °C"
)

# Identify the dates of the highest and lowest recorded values
if temperature_max.notna().any():
    hottest_index = temperature_max.idxmax()
    hottest_day = weather_data.loc[hottest_index]

    print(
        f"\nHottest recorded day by daily maximum: "
        f"{hottest_day['date'].date()}"
    )

    print(
        f"Maximum temperature on that day: "
        f"{hottest_day['temperature_2m_max']:.2f} °C"
    )

if temperature_min.notna().any():
    coldest_index = temperature_min.idxmin()
    coldest_day = weather_data.loc[coldest_index]

    print(
        f"\nColdest recorded day by daily minimum: "
        f"{coldest_day['date'].date()}"
    )

    print(
        f"Minimum temperature on that day: "
        f"{coldest_day['temperature_2m_min']:.2f} °C"
    )


# ================================================================
# 6. ANNUAL TEMPERATURE ANALYSIS
# ================================================================

print("\n\n5. ANNUAL TEMPERATURE ANALYSIS")
print("-" * 70)

annual_temperature = (
    weather_data.groupby("year")
    .agg(
        average_temperature=("temperature_2m_mean", "mean"),
        average_max_temperature=("temperature_2m_max", "mean"),
        average_min_temperature=("temperature_2m_min", "mean"),
        highest_temperature=("temperature_2m_max", "max"),
        lowest_temperature=("temperature_2m_min", "min"),
        days_recorded=("date", "nunique")
    )
    .reset_index()
)

print(annual_temperature.round(2).to_string(index=False))

annual_temperature.to_csv(
    os.path.join(OUTPUT_FOLDER, "annual_temperature_summary.csv"),
    index=False
)

# Compare the annual average temperatures
if not annual_temperature.empty:
    warmest_year_index = annual_temperature[
        "average_temperature"
    ].idxmax()

    coolest_year_index = annual_temperature[
        "average_temperature"
    ].idxmin()

    warmest_year = annual_temperature.loc[warmest_year_index]
    coolest_year = annual_temperature.loc[coolest_year_index]

    print(
        f"\nHighest annual average temperature: "
        f"{int(warmest_year['year'])}, "
        f"{warmest_year['average_temperature']:.2f} °C"
    )

    print(
        f"Lowest annual average temperature: "
        f"{int(coolest_year['year'])}, "
        f"{coolest_year['average_temperature']:.2f} °C"
    )


# ================================================================
# 7. TEMPERATURE TREND ANALYSIS
# ================================================================

print("\n\n6. TEMPERATURE TREND ANALYSIS")
print("-" * 70)

# Use complete calendar years for the long-term trend calculation.
# This avoids comparing a partial current year with full previous years.

first_year = weather_data["date"].min().year
last_year = weather_data["date"].max().year

annual_coverage = (
    weather_data.groupby("year")["date"]
    .agg(first_date="min", last_date="max", days_recorded="nunique")
    .reset_index()
)

complete_years = annual_coverage[
    (annual_coverage["first_date"].dt.month == 1)
    & (annual_coverage["first_date"].dt.day == 1)
    & (annual_coverage["last_date"].dt.month == 12)
    & (annual_coverage["last_date"].dt.day == 31)
    & (annual_coverage["days_recorded"] == 365)
]

trend_data = annual_temperature[
    annual_temperature["year"].isin(complete_years["year"])
].dropna(subset=["average_temperature"])

if len(trend_data) >= 3:
    trend_slope, trend_intercept = np.polyfit(
        trend_data["year"],
        trend_data["average_temperature"],
        1
    )

    print(
        f"Years included in trend calculation: "
        f"{int(trend_data['year'].min())} to "
        f"{int(trend_data['year'].max())}"
    )

    print(
        f"Estimated temperature trend: "
        f"{trend_slope:.3f} °C per year"
    )

    print(
        f"Estimated change per decade: "
        f"{trend_slope * 10:.2f} °C per decade"
    )

    if trend_slope > 0:
        print("The fitted trend slopes upward.")
    elif trend_slope < 0:
        print("The fitted trend slopes downward.")
    else:
        print("The fitted trend is approximately flat.")

    print(
        "Note: This is a simple statistical trend, not proof of "
        "climate change or a formal climate attribution study."
    )

else:
    print(
        "Not enough complete calendar years to estimate a reliable "
        "annual trend. At least three complete years are required."
    )


# ================================================================
# 8. MONTHLY TEMPERATURE PATTERNS
# ================================================================

print("\n\n7. MONTHLY TEMPERATURE PATTERNS")
print("-" * 70)

monthly_temperature = (
    weather_data.groupby("month")
    .agg(
        average_temperature=("temperature_2m_mean", "mean"),
        average_max_temperature=("temperature_2m_max", "mean"),
        average_min_temperature=("temperature_2m_min", "mean")
    )
    .reset_index()
)

monthly_temperature["month_name"] = monthly_temperature[
    "month"
].apply(lambda month: pd.Timestamp(year=2000, month=month, day=1).strftime("%B"))

print(monthly_temperature.round(2).to_string(index=False))

monthly_temperature.to_csv(
    os.path.join(OUTPUT_FOLDER, "monthly_temperature_summary.csv"),
    index=False
)


# ================================================================
# 9. OVERALL RAINFALL ANALYSIS
# ================================================================

print("\n\n8. OVERALL RAINFALL ANALYSIS")
print("-" * 70)

rainfall = weather_data["rain_sum"].dropna()

if not rainfall.empty:

    print(f"Total recorded rainfall: {rainfall.sum():.2f} mm")

    print(
        f"Average daily rainfall, including dry days: "
        f"{rainfall.mean():.2f} mm"
    )

    print(f"Median daily rainfall: {rainfall.median():.2f} mm")

    print(f"Highest daily rainfall: {rainfall.max():.2f} mm")

    wet_days = weather_data[weather_data["rain_sum"] > 0]

    dry_days = weather_data[
        weather_data["rain_sum"].notna()
        & (weather_data["rain_sum"] == 0)
    ]

    print(f"Days with recorded rainfall: {len(wet_days)}")
    print(f"Days with zero recorded rainfall: {len(dry_days)}")

    if len(wet_days) > 0:
        wettest_index = weather_data["rain_sum"].idxmax()
        wettest_day = weather_data.loc[wettest_index]

        print(
            f"Wettest recorded day: "
            f"{wettest_day['date'].date()}"
        )

        print(
            f"Rainfall on that day: "
            f"{wettest_day['rain_sum']:.2f} mm"
        )


# ================================================================
# 10. ANNUAL RAINFALL ANALYSIS
# ================================================================

print("\n\n9. ANNUAL RAINFALL ANALYSIS")
print("-" * 70)

annual_rainfall = (
    weather_data.groupby("year")
    .agg(
        total_rainfall=("rain_sum", "sum"),
        average_daily_rainfall=("rain_sum", "mean"),
        highest_daily_rainfall=("rain_sum", "max"),
        days_recorded=("date", "nunique")
    )
    .reset_index()
)

print(annual_rainfall.round(2).to_string(index=False))

annual_rainfall.to_csv(
    os.path.join(OUTPUT_FOLDER, "annual_rainfall_summary.csv"),
    index=False
)

# Only compare annual rainfall totals for complete calendar years
complete_year_numbers = set(complete_years["year"])

complete_annual_rainfall = annual_rainfall[
    annual_rainfall["year"].isin(complete_year_numbers)
]

if not complete_annual_rainfall.empty:
    wettest_year_index = complete_annual_rainfall[
        "total_rainfall"
    ].idxmax()

    driest_year_index = complete_annual_rainfall[
        "total_rainfall"
    ].idxmin()

    wettest_year = complete_annual_rainfall.loc[wettest_year_index]
    driest_year = complete_annual_rainfall.loc[driest_year_index]

    print(
        f"\nWettest complete year: {int(wettest_year['year'])}, "
        f"{wettest_year['total_rainfall']:.2f} mm"
    )

    print(
        f"Driest complete year: {int(driest_year['year'])}, "
        f"{driest_year['total_rainfall']:.2f} mm"
    )

else:
    print(
        "\nNo complete calendar years are available for comparing "
        "annual rainfall totals."
    )


# ================================================================
# 11. MONTHLY RAINFALL PATTERNS
# ================================================================

print("\n\n10. MONTHLY RAINFALL PATTERNS")
print("-" * 70)

# Total rainfall for each year-month combination
monthly_rainfall = (
    weather_data.groupby(["year", "month"])
    .agg(
        total_rainfall=("rain_sum", "sum"),
        average_daily_rainfall=("rain_sum", "mean"),
        wet_days=("rain_sum", lambda values: (values > 0).sum()),
        days_recorded=("date", "nunique")
    )
    .reset_index()
)

monthly_rainfall["year_month"] = (
    monthly_rainfall["year"].astype(str)
    + "-"
    + monthly_rainfall["month"].astype(str).str.zfill(2)
)

print("\nFirst 12 year-month rainfall totals:")
print(monthly_rainfall.head(12).round(2).to_string(index=False))

monthly_rainfall.to_csv(
    os.path.join(OUTPUT_FOLDER, "monthly_rainfall_summary.csv"),
    index=False
)

# Average rainfall for each calendar month across the dataset
rainfall_seasonality = (
    weather_data.groupby("month")
    .agg(
        average_monthly_rainfall=("rain_sum", "mean"),
        total_rainfall=("rain_sum", "sum"),
        average_wet_days=("rain_sum", lambda values: (values > 0).sum())
    )
    .reset_index()
)

rainfall_seasonality["month_name"] = rainfall_seasonality[
    "month"
].apply(lambda month: pd.Timestamp(year=2000, month=month, day=1).strftime("%B"))

print("\nAverage daily rainfall by calendar month:")
print(rainfall_seasonality.round(2).to_string(index=False))

rainfall_seasonality.to_csv(
    os.path.join(OUTPUT_FOLDER, "rainfall_seasonality.csv"),
    index=False
)

if not monthly_rainfall.empty:
    wettest_month_index = monthly_rainfall[
        "total_rainfall"
    ].idxmax()

    driest_month_index = monthly_rainfall[
        "total_rainfall"
    ].idxmin()

    print("\nWettest year-month in the dataset:")
    print(
        monthly_rainfall.loc[
            wettest_month_index, "year_month"
        ],
        f"with {monthly_rainfall.loc[wettest_month_index, 'total_rainfall']:.2f} mm"
    )

    print("\nDriest year-month in the dataset:")
    print(
        monthly_rainfall.loc[
            driest_month_index, "year_month"
        ],
        f"with {monthly_rainfall.loc[driest_month_index, 'total_rainfall']:.2f} mm"
    )


# ================================================================
# 12. EXTREME WEATHER SCREENING
# ================================================================

print("\n\n11. EXTREME WEATHER SCREENING")
print("-" * 70)

# Define unusually hot days using the 95th percentile of daily maximum
# temperatures. This is a data-based screening threshold, not an
# official meteorological heatwave definition.

valid_max_temps = weather_data["temperature_2m_max"].dropna()

if not valid_max_temps.empty:
    hot_threshold = valid_max_temps.quantile(0.95)

    unusually_hot_days = weather_data[
        weather_data["temperature_2m_max"] > hot_threshold
    ].copy()

    print(
        f"95th-percentile daily maximum temperature threshold: "
        f"{hot_threshold:.2f} °C"
    )

    print(f"Days above this threshold: {len(unusually_hot_days)}")

    print("\nFirst 10 unusually hot days:")
    print(
        unusually_hot_days[
            ["date", "temperature_2m_max", "temperature_2m_mean"]
        ].head(10).to_string(index=False)
    )

    unusually_hot_days.to_csv(
        os.path.join(OUTPUT_FOLDER, "unusually_hot_days.csv"),
        index=False
    )

# Identify unusually wet days using the 95th percentile of positive
# daily rainfall amounts. Dry days are excluded from this threshold.

positive_rainfall = weather_data.loc[
    weather_data["rain_sum"] > 0, "rain_sum"
].dropna()

if not positive_rainfall.empty:
    wet_threshold = positive_rainfall.quantile(0.95)

    unusually_wet_days = weather_data[
        weather_data["rain_sum"] > wet_threshold
    ].copy()

    print(
        f"\n95th-percentile wet-day rainfall threshold: "
        f"{wet_threshold:.2f} mm"
    )

    print(f"Days above this threshold: {len(unusually_wet_days)}")

    print("\nFirst 10 unusually wet days:")
    print(
        unusually_wet_days[
            ["date", "rain_sum", "precipitation_hours"]
        ].head(10).to_string(index=False)
    )

    unusually_wet_days.to_csv(
        os.path.join(OUTPUT_FOLDER, "unusually_wet_days.csv"),
        index=False
    )

else:
    print("\nNo positive rainfall values were available for screening.")


# ================================================================
# 13. WIND ANALYSIS
# ================================================================

print("\n\n12. WIND ANALYSIS")
print("-" * 70)

wind_speed = weather_data["wind_speed_10m_max"].dropna()

if not wind_speed.empty:
    print(
        f"Average daily maximum wind speed: "
        f"{wind_speed.mean():.2f} km/h"
    )

    print(
        f"Highest daily maximum wind speed: "
        f"{wind_speed.max():.2f} km/h"
    )

    print(
        f"95th-percentile daily maximum wind speed: "
        f"{wind_speed.quantile(0.95):.2f} km/h"
    )

    # Note: Wind speed units depend on the API's configured/default units.
    # Open-Meteo normally reports wind speed in km/h unless changed.

    wind_summary = (
        weather_data.groupby("month")
        .agg(
            average_max_wind_speed=("wind_speed_10m_max", "mean")
        )
        .reset_index()
    )

    wind_summary.to_csv(
        os.path.join(OUTPUT_FOLDER, "monthly_wind_summary.csv"),
        index=False
    )


# ================================================================
# 14. CORRELATION ANALYSIS
# ================================================================

print("\n\n13. CORRELATION ANALYSIS")
print("-" * 70)

correlation_columns = [
    "temperature_2m_mean",
    "temperature_2m_max",
    "temperature_2m_min",
    "wind_speed_10m_max",
    "rain_sum",
    "precipitation_sum",
    "precipitation_hours"
]

correlation_matrix = weather_data[
    correlation_columns
].corr()

print(correlation_matrix.round(2))

correlation_matrix.to_csv(
    os.path.join(OUTPUT_FOLDER, "weather_correlation_matrix.csv")
)

print(
    "\nCorrelation measures how two variables vary together. "
    "It does not prove that one variable causes another."
)


# ================================================================
# 15. VISUALIZATION 1: DAILY TEMPERATURE AND ROLLING AVERAGE
# ================================================================

print("\n\n14. GENERATING VISUALIZATIONS")
print("-" * 70)

fig1, ax1 = plt.subplots(figsize=(14, 6))

ax1.plot(
    weather_data["date"],
    weather_data["temperature_2m_mean"],
    label="Daily Mean Temperature",
    alpha=0.45,
    linewidth=0.8
)

rolling_temperature = weather_data[
    "temperature_2m_mean"
].rolling(window=30, min_periods=15).mean()

ax1.plot(
    weather_data["date"],
    rolling_temperature,
    label="30-Day Rolling Average",
    linewidth=2
)

ax1.set_title("Daily Temperature Trends in Nairobi")
ax1.set_xlabel("Date")
ax1.set_ylabel("Temperature (°C)")
ax1.legend()
ax1.grid(True, alpha=0.3)

fig1.tight_layout()

fig1.savefig(
    os.path.join(OUTPUT_FOLDER, "daily_temperature_trends.png"),
    dpi=300,
    bbox_inches="tight"
)


# ================================================================
# 16. VISUALIZATION 2: ANNUAL AVERAGE TEMPERATURE
# ================================================================

fig2, ax2 = plt.subplots(figsize=(12, 6))

ax2.plot(
    annual_temperature["year"],
    annual_temperature["average_temperature"],
    marker="o",
    linewidth=2
)

ax2.set_title("Annual Average Temperature in Nairobi")
ax2.set_xlabel("Year")
ax2.set_ylabel("Average Temperature (°C)")
ax2.grid(True, alpha=0.3)

fig2.tight_layout()

fig2.savefig(
    os.path.join(OUTPUT_FOLDER, "annual_average_temperature.png"),
    dpi=300,
    bbox_inches="tight"
)


# ================================================================
# 17. VISUALIZATION 3: MONTHLY TEMPERATURE SEASONALITY
# ================================================================

fig3, ax3 = plt.subplots(figsize=(12, 6))

ax3.plot(
    monthly_temperature["month_name"],
    monthly_temperature["average_max_temperature"],
    marker="o",
    label="Average Daily Maximum"
)

ax3.plot(
    monthly_temperature["month_name"],
    monthly_temperature["average_temperature"],
    marker="o",
    label="Average Daily Mean"
)

ax3.plot(
    monthly_temperature["month_name"],
    monthly_temperature["average_min_temperature"],
    marker="o",
    label="Average Daily Minimum"
)

ax3.set_title("Typical Temperature Patterns by Calendar Month")
ax3.set_xlabel("Month")
ax3.set_ylabel("Temperature (°C)")
ax3.legend()
ax3.grid(True, alpha=0.3)

fig3.tight_layout()

fig3.savefig(
    os.path.join(OUTPUT_FOLDER, "monthly_temperature_patterns.png"),
    dpi=300,
    bbox_inches="tight"
)


# ================================================================
# 18. VISUALIZATION 4: MONTHLY RAINFALL TOTALS
# ================================================================

fig4, ax4 = plt.subplots(figsize=(15, 6))

ax4.bar(
    monthly_rainfall["year_month"],
    monthly_rainfall["total_rainfall"]
)

ax4.set_title("Monthly Rainfall Totals in Nairobi")
ax4.set_xlabel("Year-Month")
ax4.set_ylabel("Total Rainfall (mm)")
ax4.tick_params(axis="x", rotation=90)
ax4.grid(axis="y", alpha=0.3)

fig4.tight_layout()

fig4.savefig(
    os.path.join(OUTPUT_FOLDER, "monthly_rainfall_totals.png"),
    dpi=300,
    bbox_inches="tight"
)


# ================================================================
# 19. VISUALIZATION 5: AVERAGE RAINFALL BY CALENDAR MONTH
# ================================================================

fig5, ax5 = plt.subplots(figsize=(12, 6))

ax5.bar(
    rainfall_seasonality["month_name"],
    rainfall_seasonality["average_monthly_rainfall"]
)

ax5.set_title("Average Daily Rainfall by Calendar Month")
ax5.set_xlabel("Month")
ax5.set_ylabel("Average Daily Rainfall (mm)")
ax5.grid(axis="y", alpha=0.3)

fig5.tight_layout()

fig5.savefig(
    os.path.join(OUTPUT_FOLDER, "rainfall_seasonality.png"),
    dpi=300,
    bbox_inches="tight"
)


# ================================================================
# 20. VISUALIZATION 6: ANNUAL RAINFALL TOTALS
# ================================================================

fig6, ax6 = plt.subplots(figsize=(12, 6))

ax6.bar(
    annual_rainfall["year"].astype(str),
    annual_rainfall["total_rainfall"]
)

ax6.set_title("Annual Recorded Rainfall in Nairobi")
ax6.set_xlabel("Year")
ax6.set_ylabel("Total Rainfall (mm)")
ax6.grid(axis="y", alpha=0.3)

fig6.tight_layout()

fig6.savefig(
    os.path.join(OUTPUT_FOLDER, "annual_rainfall_totals.png"),
    dpi=300,
    bbox_inches="tight"
)


# ================================================================
# 21. VISUALIZATION 7: TEMPERATURE DISTRIBUTION
# ================================================================

fig7, ax7 = plt.subplots(figsize=(12, 6))

ax7.hist(
    weather_data["temperature_2m_mean"].dropna(),
    bins=30,
    edgecolor="black"
)

ax7.set_title("Distribution of Daily Mean Temperatures")
ax7.set_xlabel("Temperature (°C)")
ax7.set_ylabel("Number of Days")
ax7.grid(axis="y", alpha=0.3)

fig7.tight_layout()

fig7.savefig(
    os.path.join(OUTPUT_FOLDER, "temperature_distribution.png"),
    dpi=300,
    bbox_inches="tight"
)


# ================================================================
# 22. VISUALIZATION 8: RAINFALL DISTRIBUTION
# ================================================================

fig8, ax8 = plt.subplots(figsize=(12, 6))

ax8.hist(
    weather_data["rain_sum"].dropna(),
    bins=30,
    edgecolor="black"
)

ax8.set_title("Distribution of Daily Rainfall")
ax8.set_xlabel("Rainfall (mm)")
ax8.set_ylabel("Number of Days")
ax8.grid(axis="y", alpha=0.3)

fig8.tight_layout()

fig8.savefig(
    os.path.join(OUTPUT_FOLDER, "rainfall_distribution.png"),
    dpi=300,
    bbox_inches="tight"
)


# ================================================================
# 23. VISUALIZATION 9: WEATHER CORRELATIONS
# ================================================================

fig9, ax9 = plt.subplots(figsize=(11, 8))

image = ax9.imshow(
    correlation_matrix,
    interpolation="nearest",
    aspect="auto",
    vmin=-1,
    vmax=1
)

fig9.colorbar(image, ax=ax9, label="Correlation Coefficient")

ax9.set_xticks(range(len(correlation_columns)))
ax9.set_yticks(range(len(correlation_columns)))

ax9.set_xticklabels(
    correlation_columns,
    rotation=75,
    ha="right"
)

ax9.set_yticklabels(correlation_columns)

for row in range(len(correlation_columns)):
    for column in range(len(correlation_columns)):
        value = correlation_matrix.iloc[row, column]

        if pd.notna(value):
            ax9.text(
                column,
                row,
                f"{value:.2f}",
                ha="center",
                va="center",
                fontsize=8
            )

ax9.set_title("Correlation Between Weather Variables")

fig9.tight_layout()

fig9.savefig(
    os.path.join(OUTPUT_FOLDER, "weather_correlation_heatmap.png"),
    dpi=300,
    bbox_inches="tight"
)


# ================================================================
# 24. VISUALIZATION 10: WIND SPEED OVER TIME
# ================================================================

fig10, ax10 = plt.subplots(figsize=(14, 6))

ax10.plot(
    weather_data["date"],
    weather_data["wind_speed_10m_max"],
    alpha=0.5,
    linewidth=0.8,
    label="Daily Maximum Wind Speed"
)

wind_rolling = weather_data[
    "wind_speed_10m_max"
].rolling(window=30, min_periods=15).mean()

ax10.plot(
    weather_data["date"],
    wind_rolling,
    linewidth=2,
    label="30-Day Rolling Average"
)

ax10.set_title("Daily Maximum Wind Speed in Nairobi")
ax10.set_xlabel("Date")
ax10.set_ylabel("Wind Speed (km/h)")
ax10.legend()
ax10.grid(True, alpha=0.3)

fig10.tight_layout()

fig10.savefig(
    os.path.join(OUTPUT_FOLDER, "wind_speed_trends.png"),
    dpi=300,
    bbox_inches="tight"
)


# ================================================================
# 25. SAVE A FINAL SUMMARY REPORT
# ================================================================

print("\n\n15. SAVING SUMMARY REPORT")
print("-" * 70)

summary_lines = [
    "KENYA WEATHER ANALYZER: EDA SUMMARY",
    "=" * 50,
    f"Dataset start date: {weather_data['date'].min().date()}",
    f"Dataset end date: {weather_data['date'].max().date()}",
    f"Number of daily records: {len(weather_data)}",
    "",
    "TEMPERATURE",
    f"Average daily mean temperature: {temperature_mean.mean():.2f} °C",
    f"Highest daily maximum temperature: {temperature_max.max():.2f} °C",
    f"Lowest daily minimum temperature: {temperature_min.min():.2f} °C",
    "",
    "RAINFALL",
    f"Total recorded rainfall: {rainfall.sum():.2f} mm",
    f"Average daily rainfall: {rainfall.mean():.2f} mm",
    f"Highest daily rainfall: {rainfall.max():.2f} mm",
    "",
    "DATA QUALITY",
    f"Duplicate dates removed: {duplicate_dates}",
    f"Rows with invalid temperature relationships: {len(invalid_temperatures)}",
    f"Rows with negative rainfall: {len(negative_rainfall)}",
    "",
    "INTERPRETATION NOTES",
    "Annual totals from incomplete calendar years should not be compared",
    "directly with complete years.",
    "Unusually hot and wet days are identified using percentile thresholds.",
    "Statistical trends and correlations do not establish causation.",
    "This analysis describes Nairobi and cannot represent every region of Kenya."
]

if len(trend_data) >= 3:
    summary_lines.extend([
        "",
        "ANNUAL TEMPERATURE TREND",
        f"Estimated trend: {trend_slope:.3f} °C per year",
        f"Estimated change per decade: {trend_slope * 10:.2f} °C per decade"
    ])

summary_text = "\n".join(summary_lines)

with open(
    os.path.join(OUTPUT_FOLDER, "eda_summary_report.txt"),
    "w",
    encoding="utf-8"
) as report_file:
    report_file.write(summary_text)

print(summary_text)


# ================================================================
# 26. DISPLAY ALL GRAPHS
# ================================================================

print("\n\nAll charts have been generated and saved.")
print(f"Output folder: {os.path.abspath(OUTPUT_FOLDER)}")
print("\nOpening visualization windows...")

# Display all created figures together

print("\nEDA ANALYSIS COMPLETED SUCCESSFULLY!")
print("=" * 70)
plt.show()








