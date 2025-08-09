from dexscreener import DexscreenerClient
from readable_number import ReadableNumber
import datetime
import numpy as np
import streamlit as st

########################################################################################
# CONSTANTS
PROJECT_DATE_START = datetime.date(2025, 7, 10)
PROJECT_INITIAL_PAYOUT = 100e3
PROJECT_DISTRIBUTION_DECREASE = 0.08 / 100
PROJECT_INITIAL_RATIO = 10e6
PROJECT_MAX_DAYS = 88
PROJECT_STAKE_FEE = 0.05

CURRENCIES = {
    "USD": ":dollar: USD",
    "ETH": ":large_blue_diamond: ETH",
    "TITANX": ":trident: TitanX",
    "TORUS": ":doughnut: Torus",
}


########################################################################################
# Get Market Data
def get_market_data():
    """Function to gather market data"""
    try:
        client = DexscreenerClient()

        # Get Torus/Titanx Pair
        torus_titanx_token_pair = client.get_token_pair(
            "ethereum", "0x7ff1f30f6e7eec2ff3f0d1b60739115bdf88190f"
        )
        st.session_state.torus_titanx = getattr(
            torus_titanx_token_pair, "price_native", 50e6
        )

        # Get Titanx/ETH Pair
        titanx_eth_token_pair = client.get_token_pair(
            "ethereum", "0xc45a81bc23a64ea556ab4cdf08a86b61cdceea8b"
        )
        st.session_state.titanx_eth = getattr(
            titanx_eth_token_pair, "price_native", 5e-11
        )

        # Get ETH/USD Pair
        eth_usd_token_pair = client.get_token_pair(
            "base", "0x96d4b53a38337a5733179751781178a2613306063c511b78cd02684739288c0a"
        )
        st.session_state.eth_usd = getattr(eth_usd_token_pair, "price_native", 4e3)
    except Exception as e:
        st.session_state.torus_titanx = 50e6
        st.session_state.titanx_eth = 5e-11
        st.session_state.eth_usd = 4e3


########################################################################################
# Initialise Data in the Session Object
def initialise_variables():
    if "investment_currency" not in st.session_state:
        st.session_state.investment_currency = CURRENCIES["ETH"]
    if "investment_amount" not in st.session_state:
        st.session_state.investment_amount = 1.0
    if "investment_length" not in st.session_state:
        st.session_state.investment_length = PROJECT_MAX_DAYS
    if "investment_date_start" not in st.session_state:
        st.session_state.investment_date_start = datetime.date.today()

    if (
        ("eth_usd" not in st.session_state)
        or ("titanx_eth" not in st.session_state)
        or ("torus_titanx" not in st.session_state)
    ):
        get_market_data()
    if "change_eth_usd" not in st.session_state:
        st.session_state.change_eth_usd = 0.0
    if "change_titanx_eth" not in st.session_state:
        st.session_state.change_titanx_eth = 0.0
    if "change_torus_titanx" not in st.session_state:
        st.session_state.change_torus_titanx = 0.0

    if "total_shares" not in st.session_state:
        st.session_state.total_shares = 3e9
    if "total_shares_growth" not in st.session_state:
        st.session_state.total_shares_growth = 0.0


########################################################################################
# Calculate Multi-Currency Investable Amounts
def calculate_investable_amounts():
    if st.session_state.investment_currency == CURRENCIES["ETH"]:
        calcs.investment_amount_usd = (
            st.session_state.investment_amount * st.session_state.eth_usd
        )
    elif st.session_state.investment_currency == CURRENCIES["TITANX"]:
        calcs.investment_amount_usd = (
            st.session_state.investment_amount
            * st.session_state.titanx_eth
            * st.session_state.eth_usd
        )
    elif st.session_state.investment_currency == CURRENCIES["TORUS"]:
        calcs.investment_amount_usd = (
            st.session_state.investment_amount
            * st.session_state.torus_titanx
            * st.session_state.titanx_eth
            * st.session_state.eth_usd
        )
    else:
        calcs.investment_amount_usd = st.session_state.investment_amount

    calcs.investment_amount_eth = calcs.investment_amount_usd / st.session_state.eth_usd
    calcs.investment_amount_titanx = calcs.investment_amount_usd / (
        st.session_state.titanx_eth * st.session_state.eth_usd
    )
    calcs.investment_amount_torus = calcs.investment_amount_usd / (
        st.session_state.torus_titanx
        * st.session_state.titanx_eth
        * st.session_state.eth_usd
    )


########################################################################################
# Calculate Various Variables
def calculate_misc():
    calcs.eth_usd_alt = max(
        0.0, (1.0 + st.session_state.change_eth_usd) * st.session_state.eth_usd
    )
    calcs.titanx_eth_alt = max(
        0.0, (1.0 + st.session_state.change_titanx_eth) * st.session_state.titanx_eth
    )
    calcs.torus_titanx_alt = max(
        0.0,
        (1.0 + st.session_state.change_torus_titanx) * st.session_state.torus_titanx,
    )

    calcs.project_days_live = (
        st.session_state.investment_date_start - PROJECT_DATE_START
    ).days + 1
    calcs.investment_date_end = (
        st.session_state.investment_date_start
        + datetime.timedelta(days=st.session_state.investment_length)
    )
    calcs.payout_on_date_start = PROJECT_INITIAL_PAYOUT * np.power(
        1 - PROJECT_DISTRIBUTION_DECREASE, calcs.project_days_live - 1
    )
    calcs.ratio_on_date_start = PROJECT_INITIAL_RATIO * np.power(
        1 + PROJECT_DISTRIBUTION_DECREASE, calcs.project_days_live - 1
    )

    calcs.payout_daily = calcs.payout_on_date_start * np.power(
        1 - PROJECT_DISTRIBUTION_DECREASE, range(st.session_state.investment_length)
    )

    calcs.total_shares_daily = st.session_state.total_shares * np.power(
        1 + st.session_state.total_shares_growth,
        range(st.session_state.investment_length),
    )


########################################################################################
# Calculate Create
def calculate_create():
    calcs.create_torus = (
        calcs.investment_amount_titanx / calcs.ratio_on_date_start
    ) * (st.session_state.investment_length / PROJECT_MAX_DAYS)

    calcs.create_shares = calcs.create_torus * st.session_state.investment_length**2
    calcs.create_est_earn_torus = np.sum(
        calcs.payout_daily * (calcs.create_shares / calcs.total_shares_daily)
    )

    calcs.create_amount_base_torus = calcs.create_torus + calcs.create_est_earn_torus
    calcs.create_amount_base_titanx = (
        calcs.create_amount_base_torus * st.session_state.torus_titanx
    )
    calcs.create_amount_base_eth = (
        calcs.create_amount_base_titanx * st.session_state.titanx_eth
    )
    calcs.create_amount_base_usd = (
        calcs.create_amount_base_eth * st.session_state.eth_usd
    )

    calcs.create_roi_base_usd = (
        calcs.create_amount_base_usd / calcs.investment_amount_usd - 1
    )
    calcs.create_roi_base_eth = (
        calcs.create_amount_base_eth / calcs.investment_amount_eth - 1
    )
    calcs.create_roi_base_titanx = (
        calcs.create_amount_base_titanx / calcs.investment_amount_titanx - 1
    )
    calcs.create_roi_base_torus = (
        calcs.create_amount_base_torus / calcs.investment_amount_torus - 1
    )

    calcs.create_amount_alt_torus = calcs.create_torus + calcs.create_est_earn_torus
    calcs.create_amount_alt_titanx = (
        calcs.create_amount_alt_torus * calcs.torus_titanx_alt
    )
    calcs.create_amount_alt_eth = calcs.create_amount_alt_titanx * calcs.titanx_eth_alt
    calcs.create_amount_alt_usd = calcs.create_amount_alt_eth * calcs.eth_usd_alt

    calcs.create_roi_alt_usd = (
        calcs.create_amount_alt_usd / calcs.investment_amount_usd - 1
    )
    calcs.create_roi_alt_eth = (
        calcs.create_amount_alt_eth / calcs.investment_amount_eth - 1
    )
    calcs.create_roi_alt_titanx = (
        calcs.create_amount_alt_titanx / calcs.investment_amount_titanx - 1
    )
    calcs.create_roi_alt_torus = (
        calcs.create_amount_alt_torus / calcs.investment_amount_torus - 1
    )


########################################################################################
# Calculate Stake
def calculate_stake():
    calcs.stake_torus = calcs.investment_amount_titanx / (
        st.session_state.torus_titanx
        + PROJECT_STAKE_FEE
        * calcs.ratio_on_date_start
        * PROJECT_MAX_DAYS
        / st.session_state.investment_length
    )
    calcs.stake_shares = calcs.stake_torus * st.session_state.investment_length**2
    calcs.stake_est_earn_torus = np.sum(
        calcs.payout_daily * (calcs.stake_shares / calcs.total_shares_daily)
    )
    calcs.stake_fee_titanx = (
        calcs.stake_torus
        * calcs.ratio_on_date_start
        * PROJECT_STAKE_FEE
        * PROJECT_MAX_DAYS
        / st.session_state.investment_length
    )
    calcs.stake_fee_eth = calcs.stake_fee_titanx * st.session_state.titanx_eth
    calcs.stake_fee_usd = calcs.stake_fee_eth * st.session_state.eth_usd
    calcs.stake_fee_torus = calcs.stake_fee_titanx / st.session_state.torus_titanx

    calcs.stake_amount_base_torus = calcs.stake_torus + calcs.stake_est_earn_torus
    calcs.stake_amount_base_titanx = (
        calcs.stake_amount_base_torus * st.session_state.torus_titanx
    )
    calcs.stake_amount_base_eth = (
        calcs.stake_amount_base_titanx * st.session_state.titanx_eth
    )
    calcs.stake_amount_base_usd = calcs.stake_amount_base_eth * st.session_state.eth_usd

    calcs.stake_roi_base_usd = (
        calcs.stake_amount_base_usd / calcs.investment_amount_usd - 1
    )
    calcs.stake_roi_base_eth = (
        calcs.stake_amount_base_eth / calcs.investment_amount_eth - 1
    )
    calcs.stake_roi_base_titanx = (
        calcs.stake_amount_base_titanx / calcs.investment_amount_titanx - 1
    )
    calcs.stake_roi_base_torus = (
        calcs.stake_amount_base_torus / calcs.investment_amount_torus - 1
    )

    calcs.stake_amount_alt_torus = calcs.stake_torus + calcs.stake_est_earn_torus
    calcs.stake_amount_alt_titanx = (
        calcs.stake_amount_alt_torus * calcs.torus_titanx_alt
    )
    calcs.stake_amount_alt_eth = calcs.stake_amount_alt_titanx * calcs.titanx_eth_alt
    calcs.stake_amount_alt_usd = calcs.stake_amount_alt_eth * calcs.eth_usd_alt

    calcs.stake_roi_alt_usd = (
        calcs.stake_amount_alt_usd / calcs.investment_amount_usd - 1
    )
    calcs.stake_roi_alt_eth = (
        calcs.stake_amount_alt_eth / calcs.investment_amount_eth - 1
    )
    calcs.stake_roi_alt_titanx = (
        calcs.stake_amount_alt_titanx / calcs.investment_amount_titanx - 1
    )
    calcs.stake_roi_alt_torus = (
        calcs.stake_amount_alt_torus / calcs.investment_amount_torus - 1
    )


########################################################################################
##############################  RENDER  ################################################


########################################################################################
# Configure Page
def config_page():
    st.set_page_config(
        page_title="Torus Simulation",
        page_icon=":doughnut:",
        layout="wide",
    )
    st.title("Torus Simulation")


########################################################################################
# Create sidebar
def section_side_bar():
    with st.sidebar:
        st.title("Simulation Parameters")

        with st.expander("Torus Investment", expanded=True):
            st.radio(
                "What Currency/Token do you hold?",
                [c[1] for c in CURRENCIES.items()],
                key="investment_currency",
            )
            st.number_input(
                "Investable Amount",
                value=st.session_state.investment_amount,
                min_value=1.0e-12,
                key="investment_amount",
            )
            st.number_input(
                "investment_length",
                value=88,
                min_value=1,
                max_value=PROJECT_MAX_DAYS,
                format="%d",
                step=1,
                key="investment_length",
            )
            st.date_input(
                "Investment Starting",
                min_value=PROJECT_DATE_START,
                value=st.session_state.investment_date_start,
                key="investment_date_start",
            )

        # Market Data
        with st.expander("Market Data", expanded=True):
            st.number_input(
                "ETH/USD",
                value=st.session_state.eth_usd,
                min_value=0.0,
                format="%.2f",
                step=1e-2,
                key="eth_usd",
            )
            st.number_input(
                "Titanx/ETH",
                value=st.session_state.titanx_eth,
                min_value=0.0,
                format="%.13f",
                step=1e-13,
                key="titanx_eth",
            )
            st.number_input(
                "Torus/Titanx",
                value=st.session_state.torus_titanx,
                min_value=0.0,
                format="%.0f",
                step=1e0,
                key="torus_titanx",
            )

            st.button("Refresh", type="secondary", on_click=get_market_data)

        with st.expander("% Market Changes at End Date", expanded=True):
            st.number_input(
                "ETH/USD",
                value=st.session_state.change_eth_usd,
                min_value=-1.0,
                format="%.4f",
                step=1e-4,
                key="change_eth_usd",
            )
            st.number_input(
                "Titanx/ETH",
                value=st.session_state.change_titanx_eth,
                min_value=-1.0,
                format="%.4f",
                step=1e-4,
                key="change_titanx_eth",
            )
            st.number_input(
                "Torus/Titanx",
                value=st.session_state.change_torus_titanx,
                min_value=-1.0,
                format="%.4f",
                step=1e-4,
                key="change_torus_titanx",
            )

        with st.expander("Torus Status", expanded=True):
            st.number_input(
                "Total Shares",
                value=st.session_state.total_shares,
                min_value=0.0,
                format="%.0f",
                step=1.0,
                key="total_shares",
            )

            st.number_input(
                "Total Shares Daily Growth",
                value=st.session_state.total_shares_growth,
                format="%.3f",
                step=0.001,
                key="total_shares_growth",
            )


########################################################################################
# Parameters Section
def section_parameters():
    with st.expander("Parameters", expanded=True):
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.subheader("Investable Amount")
            st.metric(
                label=f"Investable Amount {CURRENCIES['USD']}",
                value=str(
                    ReadableNumber(
                        calcs.investment_amount_usd,
                        use_shortform=True,
                        use_exponent_for_small_numbers=True,
                        small_number_threshold=1e-1,
                        precision=2,
                    )
                ),
            )
            st.metric(
                label=f"Investable Amount {CURRENCIES['ETH']}",
                value=str(
                    ReadableNumber(
                        calcs.investment_amount_eth,
                        use_shortform=True,
                        use_exponent_for_small_numbers=True,
                        small_number_threshold=1e-1,
                        precision=2,
                    )
                ),
            )
            st.metric(
                label=f"Investable Amount {CURRENCIES['TITANX']}",
                value=str(
                    ReadableNumber(
                        calcs.investment_amount_titanx,
                        use_shortform=True,
                        use_exponent_for_small_numbers=True,
                        small_number_threshold=1e-1,
                        precision=2,
                    )
                ),
            )
            st.metric(
                label=f"Investable Amount {CURRENCIES['TORUS']}",
                value=str(
                    ReadableNumber(
                        calcs.investment_amount_torus,
                        use_shortform=True,
                        use_exponent_for_small_numbers=True,
                        small_number_threshold=1e-1,
                        precision=2,
                    )
                ),
            )

        with col2:
            st.subheader("Time")
            st.metric(
                label="Length", value=str(st.session_state.investment_length) + " Days"
            )
            st.metric(
                label="Start Date",
                value=st.session_state.investment_date_start.strftime("%Y-%m-%d"),
            )
            st.metric(
                label="End Date", value=calcs.investment_date_end.strftime("%Y-%m-%d")
            )

        with col3:
            st.subheader(
                "Market @ Start Date",
            )
            st.metric(
                label="ETH/USD",
                value=str(ReadableNumber(st.session_state.eth_usd, precision=2)),
            )
            st.metric(
                label="Titanx/ETH",
                value=str(
                    ReadableNumber(
                        st.session_state.titanx_eth,
                        use_exponent_for_small_numbers=True,
                        significant_figures_after_decimal_point=2,
                    )
                ),
            )
            st.metric(
                label="Torus/Titanx",
                value=str(
                    ReadableNumber(
                        st.session_state.torus_titanx, use_shortform=True, precision=2
                    )
                ),
            )

        with col4:
            st.subheader(
                "Market @ End Date",
            )
            st.metric(
                label="ETH/USD",
                value=str(ReadableNumber(calcs.eth_usd_alt, precision=2)),
            )
            st.metric(
                label="Titanx/ETH",
                value=str(
                    ReadableNumber(
                        calcs.titanx_eth_alt,
                        use_exponent_for_small_numbers=True,
                        significant_figures_after_decimal_point=2,
                    )
                ),
            )
            st.metric(
                label="Torus/Titanx",
                value=str(
                    ReadableNumber(
                        calcs.torus_titanx_alt,
                        use_shortform=True,
                        precision=2,
                    )
                ),
            )


########################################################################################
# Torus State Section
def section_torus_state():
    with st.expander("Torus State", expanded=True):
        col1, col2 = st.columns(2)

        with col1:
            st.subheader(
                "Payouts",
            )
            st.metric(
                label="Days Since Launch",
                value=f"{calcs.project_days_live:,d}",
            )
            st.metric(
                label="Payout on Investment Starting Date",
                value=f"{calcs.payout_on_date_start:,.2f}",
                delta=f"{calcs.payout_on_date_start - PROJECT_INITIAL_PAYOUT:,.2f}",
            )
            st.metric(
                label="Ratio on Investment Starting Date",
                value=f"{calcs.ratio_on_date_start:,.2f}",
                delta=f"{calcs.ratio_on_date_start - PROJECT_INITIAL_RATIO:,.2f}",
            )

        with col2:
            st.subheader("Torus Status")
            st.metric(
                label="Total Shares",
                value=str(
                    ReadableNumber(
                        st.session_state.total_shares,
                        use_shortform=True,
                        use_exponent_for_small_numbers=True,
                        small_number_threshold=1e-1,
                        precision=2,
                    )
                ),
            )
            st.metric(
                label="Total Shares Daily Growth",
                value=f"{st.session_state.total_shares_growth:0.2%}",
            )


########################################################################################
# Create Section
def section_create():
    with st.expander("Create", expanded=True):
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric(
                label="Created Torus",
                value=f"{calcs.create_torus:,.2f}",
            )
            st.metric(
                label="Est. Earned Torus",
                value=str(
                    ReadableNumber(
                        calcs.create_est_earn_torus,
                        use_shortform=True,
                        use_exponent_for_small_numbers=True,
                        small_number_threshold=1e-1,
                        precision=2,
                    )
                ),
            )
            st.metric(
                label="Torus Shares",
                value=str(
                    ReadableNumber(
                        calcs.create_shares,
                        use_shortform=True,
                        use_exponent_for_small_numbers=True,
                        small_number_threshold=1e-1,
                        precision=2,
                    )
                ),
            )
        with col3:
            st.metric(
                label=f"Base ROI in {CURRENCIES['USD']}",
                value=f"{calcs.create_roi_base_usd:,.2%}",
                delta=0,
                delta_color="off",
            )
            st.metric(
                label=f"Base ROI in {CURRENCIES['ETH']}",
                value=f"{calcs.create_roi_base_eth:,.2%}",
                delta=0,
                delta_color="off",
            )
            st.metric(
                label=f"Base ROI in {CURRENCIES['TITANX']}",
                value=f"{calcs.create_roi_base_titanx:,.2%}",
                delta=0,
                delta_color="off",
            )
            st.metric(
                label=f"Base ROI in {CURRENCIES['TORUS']}",
                value=f"{calcs.create_roi_base_torus:,.2%}",
                delta=0,
                delta_color="off",
            )

        with col4:
            st.metric(
                label=f"Alternative ROI in {CURRENCIES['USD']}",
                value=f"{calcs.create_roi_alt_usd:,.2%}",
                delta=f"{calcs.create_roi_alt_usd - calcs.create_roi_base_usd:,.2%}",
            )
            st.metric(
                label=f"Alternative ROI in {CURRENCIES['ETH']}",
                value=f"{calcs.create_roi_alt_eth:,.2%}",
                delta=f"{calcs.create_roi_alt_eth - calcs.create_roi_base_eth:,.2%}",
            )
            st.metric(
                label=f"Alternative ROI in {CURRENCIES['TITANX']}",
                value=f"{calcs.create_roi_alt_titanx:,.2%}",
                delta=f"{calcs.create_roi_alt_titanx - calcs.create_roi_base_titanx:,.2%}",
            )
            st.metric(
                label=f"Alternative ROI in {CURRENCIES['TORUS']}",
                value=f"{calcs.create_roi_alt_torus:,.2%}",
                delta=f"{calcs.create_roi_alt_torus - calcs.create_roi_base_torus:,.2%}",
            )


########################################################################################
# Stake Section
def section_stake():
    with st.expander("Stake - Self Funded", expanded=True):
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric(
                label="Staked Torus",
                value=f"{calcs.stake_torus:,.2f}",
            )
            st.metric(
                label="Est. Earned Torus",
                value=str(
                    ReadableNumber(
                        calcs.stake_est_earn_torus,
                        use_shortform=True,
                        use_exponent_for_small_numbers=True,
                        small_number_threshold=1e-1,
                        precision=2,
                    )
                ),
            )
            st.metric(
                label="Torus Shares",
                value=str(
                    ReadableNumber(
                        calcs.stake_shares,
                        use_shortform=True,
                        use_exponent_for_small_numbers=True,
                        small_number_threshold=1e-1,
                        precision=2,
                    )
                ),
            )

        with col2:
            st.metric(
                label=f"Fees in {CURRENCIES['USD']}",
                value=str(
                    ReadableNumber(
                        calcs.stake_fee_usd,
                        use_shortform=True,
                        use_exponent_for_small_numbers=True,
                        small_number_threshold=1e-1,
                        precision=2,
                    )
                ),
            )
            st.metric(
                label=f"Fees in {CURRENCIES['ETH']}",
                value=str(
                    ReadableNumber(
                        calcs.stake_fee_eth,
                        use_shortform=True,
                        use_exponent_for_small_numbers=True,
                        small_number_threshold=1e-1,
                        precision=2,
                    )
                ),
            )
            st.metric(
                label=f"Fees in {CURRENCIES['TITANX']}",
                value=str(
                    ReadableNumber(
                        calcs.stake_fee_titanx,
                        use_shortform=True,
                        use_exponent_for_small_numbers=True,
                        small_number_threshold=1e-1,
                        precision=2,
                    )
                ),
            )
            st.metric(
                label=f"Fees in {CURRENCIES['TORUS']}",
                value=str(
                    ReadableNumber(
                        calcs.stake_fee_torus,
                        use_shortform=True,
                        use_exponent_for_small_numbers=True,
                        small_number_threshold=1e-1,
                        precision=2,
                    )
                ),
            )
        with col3:
            st.metric(
                label=f"Base ROI in {CURRENCIES['USD']}",
                value=f"{calcs.stake_roi_base_usd:,.2%}",
                delta=0,
                delta_color="off",
            )
            st.metric(
                label=f"Base ROI in {CURRENCIES['ETH']}",
                value=f"{calcs.stake_roi_base_eth:,.2%}",
                delta=0,
                delta_color="off",
            )
            st.metric(
                label=f"Base ROI in {CURRENCIES['TITANX']}",
                value=f"{calcs.stake_roi_base_titanx:,.2%}",
                delta=0,
                delta_color="off",
            )
            st.metric(
                label=f"Base ROI in {CURRENCIES['TORUS']}",
                value=f"{calcs.stake_roi_base_torus:,.2%}",
                delta=0,
                delta_color="off",
            )

        with col4:
            st.metric(
                label=f"Alternative ROI in {CURRENCIES['USD']}",
                value=f"{calcs.stake_roi_alt_usd:,.2%}",
                delta=f"{calcs.stake_roi_alt_usd - calcs.stake_roi_base_usd:,.2%}",
            )
            st.metric(
                label=f"Alternative ROI in {CURRENCIES['ETH']}",
                value=f"{calcs.stake_roi_alt_eth:,.2%}",
                delta=f"{calcs.stake_roi_alt_eth - calcs.stake_roi_base_eth:,.2%}",
            )
            st.metric(
                label=f"Alternative ROI in {CURRENCIES['TITANX']}",
                value=f"{calcs.stake_roi_alt_titanx:,.2%}",
                delta=f"{calcs.stake_roi_alt_titanx - calcs.stake_roi_base_titanx:,.2%}",
            )
            st.metric(
                label=f"Alternative ROI in {CURRENCIES['TORUS']}",
                value=f"{calcs.stake_roi_alt_torus:,.2%}",
                delta=f"{calcs.stake_roi_alt_torus - calcs.stake_roi_base_torus:,.2%}",
            )


########################################################################################
##############################   FLOW   ################################################


class Calculations:
    investment_amount_usd = None
    investment_amount_eth = None
    investment_amount_titanx = None
    investment_amount_torus = None

    eth_usd_alt = None
    titanx_eth_alt = None
    torus_titanx_alt = None

    project_days_live = None
    investment_date_end = None
    payout_on_date_start = None
    ratio_on_date_start = None
    payout_daily = None
    total_shares_daily = None

    create_torus = None
    create_shares = None
    create_est_earn_torus = None
    create_amount_base_usd = None
    create_amount_base_eth = None
    create_amount_base_titanx = None
    create_amount_base_torus = None
    create_amount_alt_usd = None
    create_amount_alt_eth = None
    create_amount_alt_titanx = None
    create_amount_alt_torus = None
    create_roi_base_usd = None
    create_roi_base_eth = None
    create_roi_base_titanx = None
    create_roi_base_torus = None
    create_roi_alt_usd = None
    create_roi_alt_eth = None
    create_roi_alt_titanx = None
    create_roi_alt_torus = None

    stake_torus = None
    stake_shares = None
    stake_est_earn_torus = None
    stake_amount_base_usd = None
    stake_amount_base_eth = None
    stake_amount_base_titanx = None
    stake_amount_base_torus = None
    stake_amount_alt_usd = None
    stake_amount_alt_eth = None
    stake_amount_alt_titanx = None
    stake_amount_alt_torus = None
    stake_fee_titanx = None
    stake_fee_usd = None
    stake_fee_eth = None
    stake_fee_torus = None
    stake_roi_base_usd = None
    stake_roi_base_eth = None
    stake_roi_base_titanx = None
    stake_roi_base_torus = None
    stake_roi_alt_usd = None
    stake_roi_alt_eth = None
    stake_roi_alt_titanx = None
    stake_roi_alt_torus = None


calcs = Calculations()


config_page()

initialise_variables()

calculate_investable_amounts()
calculate_misc()
calculate_create()
calculate_stake()

section_side_bar()
section_parameters()
section_create()
section_stake()
section_torus_state()
