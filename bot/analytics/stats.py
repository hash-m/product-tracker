import pandas as pd

def create_dataframe(snapshots):
    df = pd.DataFrame(
        [tuple(row) for row in snapshots],
        columns=[
            "id", "product_id", "name", "regular_price", "price", "available", "captured_at",
        ],
    )

    df["captured_at"] = pd.to_datetime(df["captured_at"])
    df = (
        df[["captured_at", "price"]]
        .dropna(subset=["price"])
        .query("price != -1")
        .sort_values("captured_at")
        .set_index("captured_at")
    )

    # keep a row only if its price differs from the previous row's
    df = df[df["price"] != df["price"].shift()]
    return df

def get_alltime(df):
    high = df["price"].max()
    low  = df["price"].min()
    mean = df["price"].mean()
    return high, low, mean

def get_diff_from_init(df):
    first_price = df["price"].iloc[0]
    current_price = df["price"].iloc[-1]

    percentage_change = ((current_price - first_price) / first_price) * 100
    return percentage_change

def get_stats(snapshots):
    df = create_dataframe(snapshots)

    if df.empty:
        return (None, None, None, None)

    high, low, mean              = get_alltime(df)
    percentage                   = get_diff_from_init(df)

    return (high, low, mean, percentage)