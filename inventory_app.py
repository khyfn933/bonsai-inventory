import streamlit as st
import sqlite3
from datetime import datetime, timedelta
import random
import os
import pandas as pd 

# --- 設定値 ---
DATABASE_NAME = "inventory.db"

# --- 1. データベース初期化と操作関数 ---

def initialize_database():
    """SQLiteデータベースとテーブルを初期化する"""
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS inventory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            product_name TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            expiration_date TEXT NOT NULL,
            serving_size INTEGER NOT NULL
        )
    """)
    conn.commit()
    conn.close()

def fetch_all_inventory():
    """データベースからすべての在庫データを取得する"""
    conn = sqlite3.connect(DATABASE_NAME) 
    cursor = conn.cursor()
    # 結果をタプル形式で取得します
    cursor.execute("SELECT * FROM inventory ORDER BY category, product_name")
    rows = cursor.fetchall()
    conn.close()
    return rows

def add_item_to_database(category, product_name, quantity, expiration_date, serving_size):
    """新しい在庫アイテムをデータベースに追加する"""
    try:
        conn = sqlite3.connect(DATABASE_NAME)
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO inventory (category, product_name, quantity, expiration_date, serving_size) VALUES (?, ?, ?, ?, ?)",
            (category, product_name, quantity, expiration_date, serving_size)
        )
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        st.error(f"データ保存中にエラーが発生しました。詳細はコンソールを確認してください。")
        print(f"DB書き込みエラー: {e}") # ユーザーには見せないが、デバッグ用に出力
        return False

# --- 2. サンプルデータ生成関数 ---
def load_sample_data():
    """サンプルデータをデータベースにロードする（初期セットアップ用）"""
    st.info("🤖 サンプルデータのロードを開始します... (30件)") 
    
    categories = ["食品", "飲料", "洗剤", "消耗品"]
    product_names = [
        "米（5kg）", "牛乳パック", "ティッシュペーパー", "生理用品", 
        "缶詰ミックス", "コーヒー豆", "スポンジ", "トイレットペーパー", 
        "調味料A", "ミネラルウォーター", "洗顔料", "マスク",
        "パスタソース", "お菓子セット", "冷凍肉", "野菜パック"
    ]
    
    sample_items = []
    for i in range(30):
        category = random.choice(categories)
        product_name = random.choice(product_names)
        quantity = random.randint(1, 50)
        random_days = random.randint(-60, 90)
        expiration_date = (datetime.now() + timedelta(days=random_days)).strftime("%Y-%m-%d")
        serving_size = random.choice([1, 2, 3]) if category != "食品" else random.randint(2, 5)

        sample_items.append((category, product_name[:14], quantity, expiration_date, serving_size))

    # 一括挿入
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    try:
        # データの全件投入を試行します。
        cursor.executemany(
            "INSERT INTO inventory (category, product_name, quantity, expiration_date, serving_size) VALUES (?, ?, ?, ?, ?)", 
            sample_items
        )
        conn.commit()
        st.success("✅ サンプルデータ30件のロードが完了しました。")
    except sqlite3.IntegrityError:
        pass # データ重複によるエラーは無視して続行
    finally:
        conn.close()

# --- 3. Streamlit UI 定義 (メインロジック) ---

st.set_page_config(page_title="🍜 在庫管理システム", layout="wide")

def display_inventory(data):
    """取得したデータをDataFrameとして表示し、期限が近いものをハイライトする"""
    if not data:
        st.warning("現在、登録されている在庫データはありません。サイドバーから新規登録を行ってください。")
        return None
    
    # DataFrameに整形して表示 (列名を明示的に指定)
    df = pd.DataFrame(data, columns=["ID", "カテゴリ", "商品名", "数量 (個)", "消費期限", "一食分"])
    st.dataframe(df, use_container_width=True) 
    
    # 警告メッセージの追加（期限切れ/近いもの）
    try:
        short_expiry = [row for row in data if datetime.strptime(row[4], "%Y-%m-%d") <= (datetime.now() + timedelta(days=30))]
        if short_expiry:
            st.markdown("---")
            st.warning(f"⚠️ 【要確認】消費期限が近い在庫が {len(short_expiry)} 点あります。直ちにご確認ください:")
            for i, row in enumerate(short_expiry[:5]): # 上位5点まで表示
                st.markdown(f"- **{row[2]}** (ID: {row[0]}, 期限: {row[4]})")
    except Exception as e:
        # 日付形式が予期せぬ形で入っている場合のエラー回避
        pass


def main_app():
    """メインアプリケーションロジック"""
    st.title("🍜 在庫管理システム (Inventory Manager)")
    st.caption("SQLiteデータベースを使用して、在庫情報を永続化します。")
    
    # --------------------
    # サイドバー: 操作パネル
    # --------------------
    with st.sidebar:
        st.header("🛠️ 機能メニュー")
        
        if st.button("✨ サンプルデータ投入", key='load_sample'):
            load_sample_data()

        st.markdown("---")
        
        # 新規登録フォームの呼び出し
        with st.expander("➕ 商品新規登録", expanded=False):
            category = st.selectbox("カテゴリ", ["食品", "飲料", "洗剤", "消耗品"])
            product_name = st.text_input("商品名")
            quantity = st.number_input("数量 (個)", min_value=1, value=1)
            # 初期値を今日+365日に設定し、最大期限を設定してユーザーをガイドする
            default_date = datetime.now() + timedelta(days=365)
            expiration_date = st.date_input("消費期限", value=default_date, max_value=datetime.now() + timedelta(days=365))
            serving_size = st.number_input("一食分相当 (目安)", min_value=1, value=1)
            
            if st.button("在庫を登録する"):
                # 日付オブジェクトから文字列に変換（DB格納形式）
                exp_date_str = expiration_date.strftime("%Y-%m-%d") 
                success = add_item_to_database(category, product_name, quantity, exp_date_str, serving_size)
                if success:
                    st.success(f"✅ {product_name} が正常に登録されました！")
                    st.experimental_rerun()


    # --------------------
    # メインエリア: 在庫一覧表示
    # --------------------
    st.header("📦 現在の在庫一覧")

    # データ取得と表示
    inventory_data = fetch_all_inventory()
    display_inventory(inventory_data)


if __name__ == "__main__":
    initialize_database() # アプリ起動時にDB構造を準備
    main_app()

