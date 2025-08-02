import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import os

# --- Configuration ---
st.set_page_config(layout="wide", page_title="What-If Scenario Simulator")
file_path = "maize_mill_simulated_sensor_data.csv"


# --- 1. Load Data ---
@st.cache_data
def load_data(file_path):
    if not os.path.exists(file_path):
        st.error(f"Error: File not found at {file_path}. Please check the path.")
        st.stop()
    df = pd.read_csv(file_path, parse_dates=["Timestamp"])
    df = df.set_index("Timestamp").sort_index()
    return df


# Load the full dataset
full_data_df = load_data(file_path)

# --- App Title and Description ---
st.title("💡 'What-If' Scenario Simulator")
st.write(
    "Explore the potential impact of changes in sensor readings on your operational data."
)

# --- Sidebar for User Input ---
st.sidebar.header("Scenario Settings")

# Select a sensor to modify
sensor_columns = ["Power_kW", "Amperage", "Vibration", "Temperature"]
selected_sensor = st.sidebar.selectbox(
    "Select a sensor to simulate changes:",
    options=sensor_columns,
    index=0,
    help="Choose which sensor's readings you want to modify for the 'What-If' scenario.",
)

# Input for percentage change
percentage_change = st.sidebar.number_input(
    "Enter percentage change (e.g., 10 for +10%, -5 for -5%):",
    min_value=-100.0,
    max_value=1000.0,
    value=10.0,
    step=1.0,
    help="Enter a positive value to increase, or a negative value to decrease the sensor readings.",
)

st.sidebar.markdown("---")
st.sidebar.header("Cost Analysis Settings")
cost_per_kw_hour = st.sidebar.number_input(
    "Cost per kW/hour (e.g., 2.50 ZAR):",
    min_value=0.0,
    value=2.50,  # Example value in ZAR
    step=0.10,
    help="Enter the average cost of electricity per kilowatt-hour.",
)

operating_hours_per_day = st.sidebar.number_input(
    "Operating hours per day:",
    min_value=1,
    max_value=24,
    value=8,
    step=1,
    help="Enter the typical number of hours your facility/machine operates per day.",
)


# --- Simulation Logic ---
@st.cache_data
def run_what_if_simulation(
    data_df, sensor, change_percent, cost_per_kw_h, op_hours_day
):
    # Create a copy to avoid modifying the original data
    simulated_df = data_df.copy()

    # Apply the percentage change to the selected sensor
    simulated_df[f"{sensor}_Simulated"] = simulated_df[sensor] * (
        1 + change_percent / 100
    )

    # Ensure simulated values don't go below zero if they represent physical quantities
    if sensor in ["Power_kW", "Amperage", "Vibration", "Temperature"]:
        simulated_df[f"{sensor}_Simulated"] = simulated_df[f"{sensor}_Simulated"].apply(
            lambda x: max(0, x)
        )

    # --- Simulate Impact on Other Metrics ---
    # Define simple, plausible relationships for the demo
    other_sensors = [s for s in sensor_columns if s != sensor]

    for other_s in other_sensors:
        simulated_df[f"{other_s}_Simulated"] = simulated_df[
            other_s
        ]  # Start with original values

        if sensor == "Power_kW":
            if other_s == "Amperage":
                simulated_df[f"{other_s}_Simulated"] = simulated_df[other_s] * (
                    1 + change_percent / 100
                )
            elif other_s == "Temperature":
                simulated_df[f"{other_s}_Simulated"] = simulated_df[other_s] * (
                    1 + change_percent / 200
                )
            elif other_s == "Vibration":
                simulated_df[f"{other_s}_Simulated"] = simulated_df[other_s] * (
                    1 + change_percent / 500
                )

        elif sensor == "Amperage":
            if other_s == "Power_kW":
                simulated_df[f"{other_s}_Simulated"] = simulated_df[other_s] * (
                    1 + change_percent / 100
                )
            elif other_s == "Temperature":
                simulated_df[f"{other_s}_Simulated"] = simulated_df[other_s] * (
                    1 + change_percent / 200
                )
            elif other_s == "Vibration":
                simulated_df[f"{other_s}_Simulated"] = simulated_df[other_s] * (
                    1 + change_percent / 500
                )

        elif sensor == "Temperature":
            if other_s == "Power_kW" or other_s == "Amperage":
                simulated_df[f"{other_s}_Simulated"] = simulated_df[other_s] * (
                    1 + change_percent / 200
                )
            elif other_s == "Vibration":
                simulated_df[f"{other_s}_Simulated"] = simulated_df[other_s] * (
                    1 + change_percent / 150
                )

        elif sensor == "Vibration":
            if other_s == "Power_kW" or other_s == "Amperage":
                simulated_df[f"{other_s}_Simulated"] = simulated_df[other_s] * (
                    1 + change_percent / 300
                )
            elif other_s == "Temperature":
                simulated_df[f"{other_s}_Simulated"] = simulated_df[other_s] * (
                    1 + change_percent / 250
                )

        # Ensure simulated values don't go below zero for other sensors too
        simulated_df[f"{other_s}_Simulated"] = simulated_df[
            f"{other_s}_Simulated"
        ].apply(lambda x: max(0, x))

    # --- Cost Analysis Calculations ---
    original_power_avg = data_df["Power_kW"].mean()
    simulated_power_avg = simulated_df["Power_kW_Simulated"].mean()

    original_daily_cost = original_power_avg * op_hours_day * cost_per_kw_h
    simulated_daily_cost = simulated_power_avg * op_hours_day * cost_per_kw_h

    daily_cost_change = simulated_daily_cost - original_daily_cost

    return simulated_df, original_daily_cost, simulated_daily_cost, daily_cost_change


# Button to run the simulation
if st.sidebar.button("Run Simulation"):
    simulated_data_df, original_daily_cost, simulated_daily_cost, daily_cost_change = (
        run_what_if_simulation(
            full_data_df,
            selected_sensor,
            percentage_change,
            cost_per_kw_hour,
            operating_hours_per_day,
        )
    )

    # --- 2. Visualization ---
    st.header(f"Simulated Impact on {selected_sensor}")

    fig = go.Figure()

    # Add original sensor data
    fig.add_trace(
        go.Scatter(
            x=simulated_data_df.index,
            y=simulated_data_df[selected_sensor],
            mode="lines",
            name=f"Original {selected_sensor}",
            line=dict(color="blue"),
        )
    )

    # Add simulated sensor data
    fig.add_trace(
        go.Scatter(
            x=simulated_data_df.index,
            y=simulated_data_df[f"{selected_sensor}_Simulated"],
            mode="lines",
            name=f"Simulated {selected_sensor}",
            line=dict(color="red"),
        )
    )

    fig.update_layout(
        title=f"Original vs. Simulated {selected_sensor} Readings ({percentage_change:.1f}% Change)",
        xaxis_title="Timestamp",
        yaxis_title=f"{selected_sensor} Value",
        height=500,
        legend_x=0,
        legend_y=1,
    )
    st.plotly_chart(fig, use_container_width=True)

    # --- 3. Key Metrics for Primary Sensor ---
    st.header("Scenario Impact Summary (Primary Sensor)")

    original_avg = full_data_df[selected_sensor].mean()
    simulated_avg = simulated_data_df[f"{selected_sensor}_Simulated"].mean()
    absolute_change = simulated_avg - original_avg
    percent_diff = (absolute_change / original_avg) * 100 if original_avg != 0 else 0

    col1, col2, col3 = st.columns(3)
    col1.metric(f"Original Average {selected_sensor}", f"{original_avg:.2f}")
    col2.metric(f"Simulated Average {selected_sensor}", f"{simulated_avg:.2f}")
    col3.metric(
        "Absolute Change", f"{absolute_change:.2f}", delta=f"{percent_diff:.2f}%"
    )

    # --- 4. Cost/Benefit Analysis ---
    st.header("Cost/Benefit Analysis (Based on Power_kW)")
    st.write(
        f"Assuming an operating cost of {cost_per_kw_hour:.2f} ZAR per kW/hour and {operating_hours_per_day} operating hours per day:"
    )

    col_cost1, col_cost2, col_cost3 = st.columns(3)
    col_cost1.metric("Original Daily Cost", f"{original_daily_cost:.2f} ZAR")
    col_cost2.metric("Simulated Daily Cost", f"{simulated_daily_cost:.2f} ZAR")
    col_cost3.metric(
        "Daily Cost Change",
        f"{daily_cost_change:.2f} ZAR",
        delta=(
            f"{daily_cost_change/original_daily_cost*100:.2f}%"
            if original_daily_cost != 0
            else "0.00%"
        ),
    )

    # --- 5. Impact on Other Metrics Visualizations ---
    st.header("Simulated Impact on Other Sensors")
    other_sensors = [s for s in sensor_columns if s != selected_sensor]

    for other_s in other_sensors:
        st.subheader(f"Impact on {other_s}")
        fig_other = go.Figure()

        # Add original other sensor data
        fig_other.add_trace(
            go.Scatter(
                x=simulated_data_df.index,
                y=simulated_data_df[other_s],
                mode="lines",
                name=f"Original {other_s}",
                line=dict(color="green"),
            )
        )

        # Add simulated other sensor data
        fig_other.add_trace(
            go.Scatter(
                x=simulated_data_df.index,
                y=simulated_data_df[f"{other_s}_Simulated"],
                mode="lines",
                name=f"Simulated {other_s}",
                line=dict(color="purple"),
            )
        )

        fig_other.update_layout(
            title=f"Original vs. Simulated {other_s} Readings",
            xaxis_title="Timestamp",
            yaxis_title=f"{other_s} Value",
            height=300,
            legend_x=0,
            legend_y=1,
        )
        st.plotly_chart(fig_other, use_container_width=True)

        # Key Metrics for Other Sensors
        original_other_avg = full_data_df[other_s].mean()
        simulated_other_avg = simulated_data_df[f"{other_s}_Simulated"].mean()
        absolute_other_change = simulated_other_avg - original_other_avg
        percent_other_diff = (
            (absolute_other_change / original_other_avg) * 100
            if original_other_avg != 0
            else 0
        )

        col_o1, col_o2, col_o3 = st.columns(3)
        col_o1.metric(f"Original Average {other_s}", f"{original_other_avg:.2f}")
        col_o2.metric(f"Simulated Average {other_s}", f"{simulated_other_avg:.2f}")
        col_o3.metric(
            "Absolute Change",
            f"{absolute_other_change:.2f}",
            delta=f"{percent_other_diff:.2f}%",
        )
        st.markdown("---")  # Separator for clarity

else:
    st.info(
        "Adjust the settings in the sidebar and click 'Run Simulation' to see the impact!"
    )
