import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns  

from sklearn.linear_model import LinearRegression
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans

# Load data
df = pd.read_csv("oakpark.csv")

numeric_cols = ["travel_time_min", "delay_min", "headway_min", "distance_km", "congestion_idx", "temp_c", "precip_mm", "wind_mps"]

df[numeric_cols] = df[numeric_cols].apply(pd.to_numeric, errors="coerce")

df["mode_label"] = df["agency"].replace({
    "CTA": "CTA",
    "METRA": "Metra",
    "TOMTOM": "Driving"
})

df = df.dropna(subset=numeric_cols)

X_base = df[["precip_mm", "congestion_idx", "temp_c", "wind_mps","delay_min", "headway_min", "distance_km"]]

# One hot encoding
X_cat = pd.get_dummies(df[["mode_label", "agency"]], drop_first=True)

X = pd.concat([X_base, X_cat], axis=1)
y = df["travel_time_min"]

# Train/test split
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.3, random_state=42
)

# Linear Regression
reg = LinearRegression()
reg.fit(X_train, y_train)

print("\nLinear Regression Results:")
print("R^2 (train):", reg.score(X_train, y_train))
print("R^2 (test) :", reg.score(X_test, y_test))

# Coefficient table
coef_table = pd.DataFrame({
    "feature": X.columns,
    "coefficient": reg.coef_
}).sort_values(by="coefficient", ascending=False)

print("\nCoefficients:")
print(coef_table)

#Plot Linear Regression 
fig, ax = plt.subplots(figsize=(12, 7))
markers = {"CTA": "o", "Driving": "s", "Metra": "D"}
norm = plt.Normalize(df["precip_mm"].min(), df["precip_mm"].max())
cmap = plt.cm.viridis
for mode, marker in markers.items():
    subset = df[df["mode_label"] == mode]
    ax.scatter(
        subset["precip_mm"],
        subset["travel_time_min"],
        c=cmap(norm(subset["precip_mm"])),
        marker=marker,
        edgecolor="black",
        s=120,
        label=mode
    )

sm = plt.cm.ScalarMappable(cmap=cmap, norm=norm)
sm.set_array([])
cbar = fig.colorbar(sm, ax=ax)
cbar.set_label("Precipitation (mm)")
ax.set_xlabel("Precipitation (mm)")
ax.set_ylabel("Travel Time (minutes)")
ax.set_title("Effect of Weather on Travel Time (Cleaned Data)")
ax.legend(title="Mode")

plt.tight_layout()
plt.show()

# K clusters 
df['hour'] = pd.to_datetime(df['timestamp_utc']).dt.hour
cluster_features = df[['travel_time_min', 'congestion_idx', 'precip_mm', 'delay_min']]
scaler = StandardScaler()
X_scaled = scaler.fit_transform(cluster_features)
kmeans_time = KMeans(n_clusters=3, random_state=42, n_init="auto")
df['time_cluster'] = kmeans_time.fit_predict(X_scaled)

print("K-Means Clustering Results:")
print("Cluster Centers (scaled feature space):")
print(pd.DataFrame(kmeans_time.cluster_centers_,columns=['travel_time_min', 'congestion_idx', 'precip_mm', 'delay_min']))
print("Cluster Membership Counts:")
print(df['time_cluster'].value_counts().sort_index())

print("\nTime-of-Day Breakdown by Cluster:")
cluster_time_table = df.groupby('time_cluster')['hour'].value_counts().unstack(fill_value=0)
print(cluster_time_table)

print("Rows with assigned clusters:")
print(df[['timestamp_utc', 'mode_label', 'travel_time_min', 'congestion_idx', 'precip_mm', 'delay_min', 'time_cluster']].head(12))

# Plot clusters
time_map = {6: "Morning", 9: "Rush Hour", 18: "Evening"}
df["time_of_day"] = df["hour"].map(time_map)

plt.figure(figsize=(10,6))

sns.scatterplot(
    data=df,
    x='congestion_idx',
    y='travel_time_min',
    hue='time_of_day',        
    style='mode_label',
    s=130,
    palette="Set2"
)

plt.title("Commute Conditions by Time of Day")
plt.xlabel("Congestion Index")
plt.ylabel("Travel Time (min)")
plt.legend(title="Time of Day")
plt.show()


df['hour'] = pd.to_datetime(df['timestamp_utc']).dt.hour
time_map = {6: "Morning", 9: "Rush Hour", 18: "Evening"}
df['time_of_day'] = df['hour'].map(time_map)

#Bar Graph
df['hour'] = pd.to_datetime(df['timestamp_utc']).dt.hour
time_map = {6: "Morning", 9: "Rush Hour", 18: "Evening"}
df['time_of_day'] = df['hour'].map(time_map)


df['time_of_day'] = pd.Categorical(
    df['time_of_day'],
    categories=["Morning", "Rush Hour", "Evening"],
    ordered=True
)

# Compute average travel time by mode & time of day
bar_data = df.groupby(['time_of_day', 'mode_label'])['travel_time_min'].mean().reset_index()

plt.figure(figsize=(10,6))
sns.barplot(
    data=bar_data,
    x='time_of_day',
    y='travel_time_min',
    hue='mode_label',
)

plt.title("Average Travel Time by Mode and Time of Day")
plt.xlabel("Time of Day")
plt.ylabel("Average Travel Time (minutes)")
plt.legend(title="Mode")
plt.tight_layout()
plt.show()