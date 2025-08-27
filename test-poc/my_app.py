import streamlit as st
import plotly.express as px
import pandas as pd
import numpy as np
from datetime import date, timedelta

st.set_page_config(layout="wide")

# --- Constants ---
SNOWFLAKE_COLORS = ['#29B5E8', '#425177', '#F8666D', '#8694A9', '#77B4D4']
SNOWFLAKE_HEATMAP_COLORS = ['#E6F6FD', '#29B5E8']

# --- MOCK DATA GENERATION ---
@st.cache_data
def generate_mock_data():
    """Generates mock data for the dashboard."""
    groups = ['Finance', 'Marketing', 'Engineering', 'Data Science']
    accounts_per_group = {
        'Finance': ['FIN_PROD', 'FIN_DEV'],
        'Marketing': ['MKT_ANALYTICS', 'MKT_OPS'],
        'Engineering': ['ENG_CORE', 'ENG_PLATFORM', 'ENG_DEVOPS'],
        'Data Science': ['DS_PROD', 'DS_SANDBOX']
    }
    
    # --- Group/Account Level Daily Data ---
    records = []
    end_date = date.today()
    start_date = end_date - timedelta(days=30)
    
    for group, accounts in accounts_per_group.items():
        for account in accounts:
            # Give each account a base storage that grows slightly
            base_storage = np.random.uniform(5, 50)
            for i in range((end_date - start_date).days):
                current_date = start_date + timedelta(days=i)
                records.append({
                    'DATE': current_date,
                    'GROUP_NAME': group,
                    'ACCOUNT_NAME': account,
                    'QUERY_COUNT': np.random.randint(500, 2000),
                    'REMOTE_SPILLOVER_GB': round(np.random.uniform(0, 50), 2),
                    'BLOCKED_QUERIES': np.random.randint(0, 15),
                    'QUEUED_QUERIES': np.random.randint(5, 50),
                    'LONG_RUNNING_QUERIES': np.random.randint(0, 5),
                    'CREDITS_USED_DAILY': round(np.random.uniform(10, 150), 2),
                    'STORAGE_USED_TB': round(base_storage + (i * np.random.uniform(0.01, 0.05)), 2)
                })
    daily_data = pd.DataFrame(records)

    # --- Account Level Warehouse Data ---
    warehouse_records = []
    days_of_week = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    for group, accounts in accounts_per_group.items():
        for account in accounts:
            for wh in ['XS_COMPUTE', 'S_COMPUTE', 'M_COMPUTE']:
                for day in days_of_week:
                    warehouse_records.append({
                        'ACCOUNT_NAME': account,
                        'WAREHOUSE_NAME': f"{account}_{wh}",
                        'DAY_OF_WEEK': day,
                        'AVG_UTILIZATION_PERCENT': round(np.random.uniform(5, 95), 2)
                    })
    warehouse_data = pd.DataFrame(warehouse_records)

    # --- Query History Data ---
    query_records = []
    query_texts = [
        "SELECT * FROM sales_fact WHERE region = 'NA' AND sale_date > '2023-01-01';",
        "SELECT c.customer_name, SUM(o.order_total) FROM orders o JOIN customers c ON o.customer_id = c.id GROUP BY 1 ORDER BY 2 DESC;",
        "WITH monthly_revenue AS (SELECT date_trunc('month', order_date) as month, SUM(revenue) as total_rev FROM revenue_table GROUP BY 1) SELECT * FROM monthly_revenue;",
        "COPY INTO production.public.main_table FROM @data_stage/new_files/;",
        "SELECT * FROM very_large_table vlt JOIN another_large_table alt ON vlt.join_key = alt.join_key WHERE vlt.filter_col = 'some_value';",
        "CALL my_database.my_schema.my_stored_procedure(arg1, arg2);"
    ]
    for group, accounts in accounts_per_group.items():
        for account in accounts:
            # Generate ~100 sample queries per account over the 30 day period
            for _ in range(100):
                query_date = end_date - timedelta(days=np.random.randint(0, 29))
                query_records.append({
                    'ACCOUNT_NAME': account,
                    'DATE': query_date,
                    'QUERY_ID': f"01a{np.random.randint(10000, 99999)}-{np.random.randint(1000, 9999)}",
                    'QUERY_TEXT': np.random.choice(query_texts),
                    'EXECUTION_TIME_SECONDS': np.random.randint(10, 600) if np.random.rand() > 0.1 else np.random.randint(1, 9),
                    'REMOTE_SPILLOVER_GB': round(np.random.uniform(0.1, 5), 2) if np.random.rand() > 0.8 else 0,
                    'QUEUED_TIME_SECONDS': np.random.randint(5, 120) if np.random.rand() > 0.9 else 0,
                    'BLOCKED_TIME_SECONDS': np.random.randint(5, 120) if np.random.rand() > 0.95 else 0,
                    'COMPILATION_TIME_SECONDS': round(np.random.uniform(0.1, 1.5), 2),
                    'BYTES_SPILLED_TO_LOCAL_STORAGE': np.random.randint(1024, 1024*1024*50) if np.random.rand() > 0.9 else 0,
                    'QUERY_RESULT_FROM_CACHE': np.random.rand() < 0.4 # 40% chance of being from cache
                })
    query_history_data = pd.DataFrame(query_records)
    
    return daily_data, warehouse_data, query_history_data

def render_organization_view(org_df, date_range_days):
    """Renders the UI for the Organization level view."""
    st.title("🏢 Organization Overview")

    col1, col2 = st.columns(2)
    total_credits = org_df['CREDITS_USED'].sum()
    total_storage = org_df['STORAGE_USED_TB'].sum()
    col1.metric(f"Total Credits Consumed ({date_range_days}d)", f"{total_credits:,.0f}")
    col2.metric("Total Storage Used (TB)", f"{total_storage:,.2f}")
    
    st.header("Credit Consumption by Group")
    fig = px.bar(org_df, x='GROUP_NAME', y='CREDITS_USED', title="Total Credits Used per Group", color='GROUP_NAME',
                 labels={'GROUP_NAME': 'Group', 'CREDITS_USED': 'Credits Used'}, color_discrete_sequence=SNOWFLAKE_COLORS)
    st.plotly_chart(fig, use_container_width=True)
    
    st.header("Storage Usage by Group")
    fig_storage = px.bar(org_df, x='GROUP_NAME', y='STORAGE_USED_TB', title="Total Storage Used (TB) per Group", color='GROUP_NAME',
                 labels={'GROUP_NAME': 'Group', 'STORAGE_USED_TB': 'Storage Used (TB)'}, color_discrete_sequence=SNOWFLAKE_COLORS)
    st.plotly_chart(fig_storage, use_container_width=True)
    
    st.header("Query & Storage Metrics by Group")
    st.dataframe(org_df.style.highlight_max(axis=0, subset=['CREDITS_USED', 'TOTAL_QUERIES', 'STORAGE_USED_TB'], color='lightgreen'), use_container_width=True)

def render_group_view(daily_df, date_range_days):
    """Renders the UI for the Group level view."""
    st.title("👥 Group Level Analysis")
    selected_group = st.selectbox("Select a Group", options=daily_df['GROUP_NAME'].unique())
    
    if selected_group:
        group_data = daily_df[daily_df['GROUP_NAME'] == selected_group]
        group_daily_summary = group_data.groupby('DATE').agg({
            'QUERY_COUNT': 'sum',
            'REMOTE_SPILLOVER_GB': 'sum',
            'BLOCKED_QUERIES': 'sum',
            'QUEUED_QUERIES': 'sum',
            'STORAGE_USED_TB': 'sum'
        }).reset_index()
        
        st.header(f"Metrics for '{selected_group}' Group")
        
        col1, col2, col3, col4 = st.columns(4)
        col1.metric(f"Total Queries ({date_range_days}d)", f"{group_daily_summary['QUERY_COUNT'].sum():,}")
        col2.metric("Total Remote Spillover (GB)", f"{group_daily_summary['REMOTE_SPILLOVER_GB'].sum():,.2f}")
        col3.metric("Total Blocked Queries", f"{group_daily_summary['BLOCKED_QUERIES'].sum():,}")
        latest_storage_group = group_daily_summary['STORAGE_USED_TB'].iloc[-1] if not group_daily_summary.empty else 0
        col4.metric("Current Storage Used (TB)", f"{latest_storage_group:,.2f}")
        
        st.subheader("Daily Query Usage")
        fig = px.line(group_daily_summary, x='DATE', y='QUERY_COUNT', title="Daily Query Count",
                      color_discrete_sequence=[SNOWFLAKE_COLORS[0]])
        st.plotly_chart(fig, use_container_width=True)
        
        st.subheader("Spillover, Blocked, and Queued Queries")
        performance_color_map = {
            'REMOTE_SPILLOVER_GB': SNOWFLAKE_COLORS[2], # Red
            'BLOCKED_QUERIES': '#F27D52', # Orange
            'QUEUED_QUERIES': SNOWFLAKE_COLORS[1]  # Dark Blue/Grey
        }
        fig2 = px.line(group_daily_summary, x='DATE', y=['REMOTE_SPILLOVER_GB', 'BLOCKED_QUERIES', 'QUEUED_QUERIES'],
                       title="Daily Performance Issues",
                       color_discrete_map=performance_color_map)
        st.plotly_chart(fig2, use_container_width=True)
        
        st.subheader("Daily Storage Usage (TB)")
        fig3 = px.area(group_daily_summary, x='DATE', y='STORAGE_USED_TB', title="Daily Storage Usage (TB)",
                      color_discrete_sequence=[SNOWFLAKE_COLORS[4]])
        st.plotly_chart(fig3, use_container_width=True)

        st.header(f"Account Performance Breakdown ({date_range_days}d)")
        account_perf_summary = group_data.groupby('ACCOUNT_NAME').agg(
            LONG_RUNNING_QUERIES=('LONG_RUNNING_QUERIES', 'sum'),
            REMOTE_SPILLOVER_GB=('REMOTE_SPILLOVER_GB', 'sum'),
            QUEUED_QUERIES=('QUEUED_QUERIES', 'sum'),
            BLOCKED_QUERIES=('BLOCKED_QUERIES', 'sum')
        ).reset_index()

        st.dataframe(
            account_perf_summary.rename(columns={
                'ACCOUNT_NAME': 'Account',
                'LONG_RUNNING_QUERIES': 'Long Running Queries',
                'REMOTE_SPILLOVER_GB': 'Remote Spillover (GB)',
                'QUEUED_QUERIES': 'Queued Queries',
                'BLOCKED_QUERIES': 'Blocked Queries'
            }),
            use_container_width=True,
            hide_index=True
        )

def render_account_view(daily_df, warehouse_df, query_history_df, start_date_filter, end_date_filter):
    """Renders the UI for the Account level view."""
    st.title("👤 Account Level Deep Dive")
    
    # Dependent selectboxes
    selected_group_for_account = st.selectbox("Select a Group", options=daily_df['GROUP_NAME'].unique(), key='group_select')
    available_accounts = daily_df[daily_df['GROUP_NAME'] == selected_group_for_account]['ACCOUNT_NAME'].unique()
    selected_account = st.selectbox("Select an Account", options=available_accounts, key='account_select')
    
    if selected_account:
        account_data = daily_df[daily_df['ACCOUNT_NAME'] == selected_account]
        
        # Filter query history for the selected account and date range
        account_query_data = query_history_df[
            (query_history_df['ACCOUNT_NAME'] == selected_account) &
            (query_history_df['DATE'] >= start_date_filter) &
            (query_history_df['DATE'] <= end_date_filter)
        ]

        st.header(f"Metrics for '{selected_account}' Account")
        
        col1, col2, col3, col4, col5 = st.columns(5)
        date_range_days = (end_date_filter - start_date_filter).days + 1
        col1.metric(f"Total Queries ({date_range_days}d)", f"{account_data['QUERY_COUNT'].sum():,}")
        col2.metric("Total Remote Spillover (GB)", f"{account_data['REMOTE_SPILLOVER_GB'].sum():,.2f}")
        col3.metric("Total Blocked Queries", f"{account_data['BLOCKED_QUERIES'].sum():,}")
        latest_storage_account = account_data['STORAGE_USED_TB'].iloc[-1] if not account_data.empty else 0
        col4.metric("Current Storage Used (TB)", f"{latest_storage_account:,.2f}")
        if not account_query_data.empty:
            cache_hit_ratio = (account_query_data['QUERY_RESULT_FROM_CACHE'].sum() / len(account_query_data)) * 100
        else:
            cache_hit_ratio = 0
        col5.metric("Cache Hit Ratio", f"{cache_hit_ratio:.1f}%")
        
        st.subheader("Daily Query Usage")
        fig = px.line(account_data, x='DATE', y='QUERY_COUNT', title="Daily Query Count",
                      color_discrete_sequence=[SNOWFLAKE_COLORS[0]])
        st.plotly_chart(fig, use_container_width=True)
        
        st.subheader("Spillover, Blocked, and Queued Queries")
        performance_color_map = {
            'REMOTE_SPILLOVER_GB': SNOWFLAKE_COLORS[2], # Red
            'BLOCKED_QUERIES': '#F27D52', # Orange
            'QUEUED_QUERIES': SNOWFLAKE_COLORS[1]  # Dark Blue/Grey
        }
        fig2 = px.line(account_data, x='DATE', y=['REMOTE_SPILLOVER_GB', 'BLOCKED_QUERIES', 'QUEUED_QUERIES'],
                       title="Daily Performance Issues",
                       color_discrete_map=performance_color_map)
        st.plotly_chart(fig2, use_container_width=True)

        st.subheader("Daily Storage Usage (TB)")
        fig_storage_acc = px.area(account_data, x='DATE', y='STORAGE_USED_TB', title="Daily Storage Usage (TB)",
                              color_discrete_sequence=[SNOWFLAKE_COLORS[4]])
        st.plotly_chart(fig_storage_acc, use_container_width=True)
        
        st.header("Warehouse Utilization")
        wh_data = warehouse_df[warehouse_df['ACCOUNT_NAME'] == selected_account]

        # Create a pivot table for the heatmap
        heatmap_data = wh_data.pivot(index='WAREHOUSE_NAME', columns='DAY_OF_WEEK', values='AVG_UTILIZATION_PERCENT')
        
        # Ensure days of week are in order
        days_of_week_ordered = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        heatmap_data = heatmap_data[days_of_week_ordered]

        fig3 = px.imshow(heatmap_data,
                         labels=dict(x="Day of Week", y="Warehouse", color="Avg Utilization (%)"),
                         title="Warehouse Utilization Heatmap by Day of Week",
                         text_auto=True, aspect="auto",
                         color_continuous_scale=SNOWFLAKE_HEATMAP_COLORS)
        fig3.update_xaxes(side="top")
        st.plotly_chart(fig3, use_container_width=True)

        st.header("Top Performance Offenders by Query")

        if not account_query_data.empty:
            # Top 10 Long Running Queries
            st.subheader("Top 10 Longest Running Queries")
            long_running = account_query_data.nlargest(10, 'EXECUTION_TIME_SECONDS')[['QUERY_ID', 'QUERY_TEXT', 'EXECUTION_TIME_SECONDS', 'COMPILATION_TIME_SECONDS']]
            st.dataframe(
                long_running.rename(columns={
                    'QUERY_ID': 'Query ID', 
                    'QUERY_TEXT': 'Query Text', 
                    'EXECUTION_TIME_SECONDS': 'Execution Time (s)',
                    'COMPILATION_TIME_SECONDS': 'Compilation Time (s)'
                }),
                use_container_width=True, hide_index=True
            )

            # Top 10 Remote Spillover
            st.subheader("Top 10 Queries by Remote Spillover")
            spillover_df = account_query_data[account_query_data['REMOTE_SPILLOVER_GB'] > 0]
            if not spillover_df.empty:
                spillover = spillover_df.nlargest(10, 'REMOTE_SPILLOVER_GB')[['QUERY_ID', 'QUERY_TEXT', 'REMOTE_SPILLOVER_GB']]
                st.dataframe(
                    spillover.rename(columns={'QUERY_ID': 'Query ID', 'QUERY_TEXT': 'Query Text', 'REMOTE_SPILLOVER_GB': 'Spillover (GB)'}),
                    use_container_width=True, hide_index=True
                )
            else:
                st.write("No queries with remote spillover in the selected period.")

            # Top 10 Queries by Local Disk Spillover
            st.subheader("Top 10 Queries by Local Disk Spillover")
            local_spill_df = account_query_data[account_query_data['BYTES_SPILLED_TO_LOCAL_STORAGE'] > 0].copy()
            if not local_spill_df.empty:
                # Convert bytes to MB for better readability
                local_spill_df['LOCAL_SPILLOVER_MB'] = (local_spill_df['BYTES_SPILLED_TO_LOCAL_STORAGE'] / (1024*1024)).round(2)
                local_spill = local_spill_df.nlargest(10, 'BYTES_SPILLED_TO_LOCAL_STORAGE')[['QUERY_ID', 'QUERY_TEXT', 'LOCAL_SPILLOVER_MB']]
                st.dataframe(
                    local_spill.rename(columns={'QUERY_ID': 'Query ID', 'QUERY_TEXT': 'Query Text', 'LOCAL_SPILLOVER_MB': 'Local Spillover (MB)'}),
                    use_container_width=True, hide_index=True
                )
            else:
                st.write("No queries with local disk spillover in the selected period.")

            # Top 10 Queued Queries
            st.subheader("Top 10 Longest Queued Queries")
            queued_df = account_query_data[account_query_data['QUEUED_TIME_SECONDS'] > 0]
            if not queued_df.empty:
                queued = queued_df.nlargest(10, 'QUEUED_TIME_SECONDS')[['QUERY_ID', 'QUERY_TEXT', 'QUEUED_TIME_SECONDS']]
                st.dataframe(
                    queued.rename(columns={'QUERY_ID': 'Query ID', 'QUERY_TEXT': 'Query Text', 'QUEUED_TIME_SECONDS': 'Queue Time (s)'}),
                    use_container_width=True, hide_index=True
                )
            else:
                st.write("No queued queries in the selected period.")

            # Top 10 Blocked Queries
            st.subheader("Top 10 Longest Blocked Queries")
            blocked_df = account_query_data[account_query_data['BLOCKED_TIME_SECONDS'] > 0]
            if not blocked_df.empty:
                blocked = blocked_df.nlargest(10, 'BLOCKED_TIME_SECONDS')[['QUERY_ID', 'QUERY_TEXT', 'BLOCKED_TIME_SECONDS']]
                st.dataframe(
                    blocked.rename(columns={'QUERY_ID': 'Query ID', 'QUERY_TEXT': 'Query Text', 'BLOCKED_TIME_SECONDS': 'Blocked Time (s)'}),
                    use_container_width=True, hide_index=True
                )
            else:
                st.write("No blocked queries in the selected period.")
        else:
            st.write("No query history data available for the selected account and date range.")

def main():
    """Main function to run the Streamlit app."""
    # --- LOAD DATA ---
    daily_df_full, warehouse_df, query_history_df = generate_mock_data()

    # --- SIDEBAR NAVIGATION ---
    st.sidebar.title("Snowflake Monitor")
    view_level = st.sidebar.radio(
        "Select View Level",
        ('Organization', 'Group', 'Account')
    )

    st.sidebar.header("Date Range Filter")

    # The mock data is for the last 30 days.
    min_date = daily_df_full['DATE'].min()
    max_date = daily_df_full['DATE'].max()

    start_date_filter = st.sidebar.date_input(
        "Start date",
        value=min_date,
        min_value=min_date,
        max_value=max_date
    )

    end_date_filter = st.sidebar.date_input(
        "End date",
        value=max_date,
        min_value=start_date_filter,
        max_value=max_date
    )

    # --- FILTER & AGGREGATE DATA ---
    mask = (daily_df_full['DATE'] >= start_date_filter) & (daily_df_full['DATE'] <= end_date_filter)
    daily_df = daily_df_full[mask].copy()
    date_range_days = (end_date_filter - start_date_filter).days + 1

    # --- RENDER MAIN PAGE ---
    if view_level == 'Organization':
        if not daily_df.empty:
            # Re-calculate Organization Level Data based on filtered data
            latest_storage = daily_df.loc[daily_df.groupby(['GROUP_NAME', 'ACCOUNT_NAME'])['DATE'].idxmax()]
            org_storage = latest_storage.groupby('GROUP_NAME')['STORAGE_USED_TB'].sum().reset_index()
            org_summary = daily_df.groupby('GROUP_NAME').agg(CREDITS_USED=('CREDITS_USED_DAILY', 'sum'), TOTAL_QUERIES=('QUERY_COUNT', 'sum')).reset_index()
            org_df = pd.merge(org_summary, org_storage, on='GROUP_NAME')
            org_df['CREDITS_USED'] = org_df['CREDITS_USED'].round(0)
            render_organization_view(org_df, date_range_days)
        else:
            st.warning("No data available for the selected date range.")

    elif view_level == 'Group':
        if not daily_df.empty:
            render_group_view(daily_df, date_range_days)
        else:
            st.warning("No data available for the selected date range.")

    elif view_level == 'Account':
        if not daily_df.empty:
            render_account_view(daily_df, warehouse_df, query_history_df, start_date_filter, end_date_filter)
        else:
            st.warning("No data available for the selected date range.")

if __name__ == "__main__":
    main()
