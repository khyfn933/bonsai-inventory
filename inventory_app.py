import os
import random
import sqlite3
from datetime import datetime, timedelta

import pandas as pd
import streamlit as st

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
            expiration_date TEXT NOT NULL, -- YYYY-MM-DD形式で保存
            serving_size REAL NOT NULL
        )
    """)
    conn.commit()
    conn.close()


def fetch_all_inventory():
    """データベースからすべての在庫データを取得する"""
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM inventory ORDER BY category, product_name")
    rows = cursor.fetchall()
    conn.close()
    return rows


def add_item_to_database(
    category, product_name, quantity, expiration_date, serving_size
):
    """新しい在庫アイテムをデータベースに追加する"""
    try:
        conn = sqlite3.connect(DATABASE_NAME)
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO inventory (category, product_name, quantity, expiration_date, serving_size)
            VALUES (?, ?, ?, ?, ?)
            """,
            (category, product_name, quantity, expiration_date, serving_size),
        )
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        st.error("データ保存中にエラーが発生しました。")
        print(f"DB書き込みエラー: {e}")
        return False


def update_item_database(item_id, new_quantity=None, new_serving_size=None):
    """既存のアイテムを更新する"""
    try:
        conn = sqlite3.connect(DATABASE_NAME)
        cursor = conn.cursor()

        if new_quantity is not None and new_serving_size is not None:
            cursor.execute(
                "UPDATE inventory SET quantity=?, serving_size=? WHERE id=?",
                (new_quantity, new_serving_size, item_id),
            )
        elif new_quantity is not None:
            cursor.execute(
                "UPDATE inventory SET quantity=? WHERE id=?",
                (new_quantity, item_id),
            )
        elif new_serving_size is not None:
            cursor.execute(
                "UPDATE inventory SET serving_size=? WHERE id=?",
                (new_serving_size, item_id),
            )
        else:
            conn.close()
            return False

        conn.commit()
        conn.close()
        return True
    except Exception as e:
        st.error("アイテムの更新中にエラーが発生しました。")
        print(f"DB更新エラー: {e}")
        return False


def delete_item_database(item_id):
    """データベースからアイテムを完全に削除する"""
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM inventory WHERE id=?", (item_id,))
    conn.commit()
    conn.close()
    return True


# --- 2. サンプルデータ生成関数 ---


def load_sample_data():
    """サンプルデータをデータベースにロードする"""
    categories = ["食品", "飲料", "洗剤", "消耗品"]
    product_names = [
        "米（5kg）",
        "牛乳パック",
        "ティッシュペーパー",
        "生理用品",
        "缶詰ミックス",
        "コーヒー豆",
        "スポンジ",
        "トイレットペーパー",
        "調味料A",
        "ミネラルウォーター",
        "洗顔料",
        "マスク",
        "パスタソース",
        "お菓子セット",
        "冷凍肉",
        "野菜パック",
    ]

    sample_items = []
    for _ in range(30):
        category = random.choice(categories)
        product_name = random.choice(product_names)
        quantity = random.randint(1, 50)
        random_days = random.randint(-60, 90)
        expiration_date = (datetime.now() + timedelta(days=random_days)).strftime(
            "%Y-%m-%d"
        )
        serving_size = round(random.uniform(1, 3), 1)
        sample_items.append(
            (category, product_name[:14], quantity, expiration_date, serving_size)
        )

    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    try:
        cursor.executemany(
            """
            INSERT INTO inventory (category, product_name, quantity, expiration_date, serving_size)
            VALUES (?, ?, ?, ?, ?)
            """,
            sample_items,
        )
        conn.commit()
        st.success("✅ サンプルデータ30件のロードが完了しました。")
    except sqlite3.IntegrityError as e:
        st.error(f"サンプルデータ投入エラー: {e}")
    finally:
        conn.close()


# --- 3. UI表示とロジック ---


def display_inventory(data):
    """取得したデータをDataFrameとして表示し、フィルタリング/ソート機能を追加する"""
    if not data:
        st.warning("現在、登録されている在庫データはありません。")
        return None, 0.0

    st.subheader("🔍 在庫絞り込みと並び替え")

    col1, col2, col3 = st.columns(3)
    with col1:
        categories = sorted(list(set(row[1] for row in data)))
        selected_category = st.selectbox(
            "カテゴリで絞り込む", ["全カテゴリ"] + categories
        )
    with col2:
        products = sorted(list(set(row[2] for row in data)))
        selected_product = st.selectbox("商品名で絞り込む", ["全商品"] + products)
    with col3:
        sort_by = st.selectbox(
            "並び替えの基準", ["商品名", "消費期限", "食分相当"]
        )
        sort_order = st.radio("並び順", ("昇順", "降順"), horizontal=True)

    filtered_data = data[:]
    if selected_category != "全カテゴリ":
        filtered_data = [
            row for row in filtered_data if row[1] == selected_category
        ]
    if selected_product != "全商品":
        filtered_data = [
            row for row in filtered_data if row[2] == selected_product
        ]

    if not filtered_data:
        st.info("条件に一致する在庫データはありません。")
        return [], 0.0

    temp_df = pd.DataFrame(
        filtered_data,
        columns=["ID", "カテゴリ", "商品名", "数量 (個)", "消費期限", "食分"],
    )
    ascending = sort_order == "昇順"

    if sort_by == "商品名":
        temp_df = temp_df.sort_values(by="商品名", ascending=ascending)
    elif sort_by == "消費期限":
        temp_df["Date"] = pd.to_datetime(
            temp_df["消費期限"], format="%Y-%m-%d", errors="coerce"
        )
        temp_df = temp_df.sort_values(by="Date", ascending=ascending).drop(
            columns=["Date"]
        )
    elif sort_by == "食分相当":
        temp_df = temp_df.sort_values(by="食分", ascending=ascending)

    final_data = [tuple(row) for row in temp_df.values]

    # 合計食分相当数（数量 × 一食分）を計算
    total_serving_size = sum(
        row[3] * row[5] for row in final_data if row[1] in ("食品", "飲料")
    )

    st.markdown("---")
    st.info(
        f"🌟 **システムサマリー**：食品・飲料の総食分相当数（数量×一食分）： **{total_serving_size:.1f} 食**"
    )

    st.subheader("📋 詳細在庫リスト")
    df_display = temp_df.copy()

    def format_expiry(date_str):
        try:
            dt_obj = datetime.strptime(str(date_str), "%Y-%m-%d")
            return f"{dt_obj.year}年{dt_obj.month}月"
        except ValueError:
            return str(date_str)

    df_display["消費期限(年/月)"] = df_display["消費期限"].apply(format_expiry)
    df_display = df_display.rename(columns={"食分": "一食分"})
    df_display = df_display[
        ["ID", "カテゴリ", "商品名", "数量 (個)", "消費期限(年/月)", "一食分"]
    ]

    st.dataframe(df_display, use_container_width=True, hide_index=True)

    return final_data, total_serving_size


def handle_item_management():
    """アイテムの更新、削除を行う専用セクション"""
    st.markdown("### 🗑️ 在庫品の操作（編集・削除）")

    all_data = fetch_all_inventory()
    if not all_data:
        return

    item_ids = [row[0] for row in all_data]
    selected_option = st.selectbox(
        "操作したいアイテムのIDを選んでください", ["--- (未選択) ---"] + item_ids
    )

    if selected_option == "--- (未選択) ---":
        return

    target_id = int(selected_option)
    target_item = next((row for row in all_data if row[0] == target_id), None)
    if not target_item:
        st.error("指定されたIDの在庫データが見つかりません。")
        return

    current_quantity = int(target_item[3])
    current_serving_size = float(target_item[5])

    st.subheader(f"📘 編集対象アイテム: {target_item[2]} (ID: {target_id})")
    st.write(
        f"現在の在庫：数量={current_quantity}個, 消費期限={target_item[4]}, 食分単価={current_serving_size:.1f}"
    )

    with st.expander("✏️ 在庫を消費/変更する", expanded=True):
        action = st.radio(
            "操作の種類を選択してください",
            ["在庫の減少 (使用/廃棄)", "数量の増加 (新規入荷)"],
        )

        colA, colB = st.columns(2)
        with colA:
            if action == "在庫の減少 (使用/廃棄)":
                delta_qty = st.number_input(
                    "減らす数量 (個)",
                    min_value=1,
                    max_value=max(1, current_quantity),
                    value=1,
                    key="dec_qty",
                )
            else:
                delta_qty = st.number_input(
                    "増やす数量 (個)",
                    min_value=1,
                    value=1,
                    key="inc_qty",
                )
        with colB:
            new_serving = st.number_input(
                "食分単価の変更",
                min_value=0.1,
                max_value=100.0,
                value=current_serving_size,
                step=0.1,
                key="update_serv",
            )

        if st.button("変更内容を適用する"):
            if action == "在庫の減少 (使用/廃棄)":
                if delta_qty > current_quantity:
                    st.error("消費する数量が現在の在庫より多いです。")
                else:
                    updated_qty = current_quantity - delta_qty
                    if update_item_database(
                        target_id,
                        new_quantity=updated_qty,
                        new_serving_size=new_serving,
                    ):
                        st.success(
                            f"✅ {target_item[2]} を {delta_qty} 個減らし、残り {updated_qty} 個にしました。"
                        )
                        st.rerun()
            else:
                updated_qty = current_quantity + delta_qty
                if update_item_database(
                    target_id,
                    new_quantity=updated_qty,
                    new_serving_size=new_serving,
                ):
                    st.success(
                        f"✅ {target_item[2]} を {delta_qty} 個増やし、合計 {updated_qty} 個にしました。"
                    )
                    st.rerun()

    st.markdown("#### ⚠️ 削除")
    confirm_delete = st.checkbox("削除を確認しました", key="confirm_delete_cb")
    if st.button("💣 この商品を完全にシステムから削除する", key="delete_btn"):
        if not confirm_delete:
            st.warning("削除するには先に「削除を確認しました」にチェックを入れてください。")
        else:
            if delete_item_database(target_id):
                st.balloons()
                st.success(f"🎉 {target_item[2]} をシステムから完全に削除しました。")
                st.rerun()


# --- 4. メインアプリケーションロジック ---


def main_app():
    """メインアプリケーションの実行フロー"""
    st.title("🍜 在庫管理システム (Inventory Manager)")
    st.caption("SQLiteデータベースを使用して、在庫情報を永続化します。")

    inventory_data = fetch_all_inventory()
    if inventory_data:
        display_inventory(inventory_data)
    else:
        st.warning("現在、登録されている在庫データはありません。")

    with st.sidebar:
        st.header("🛠️ 機能メニュー")

        if st.button("✨ サンプルデータ投入", key="load_sample"):
            load_sample_data()
            st.rerun()

        st.markdown("---")

        with st.expander("➕ 商品新規登録", expanded=False):
            category = st.selectbox("カテゴリ", ["食品", "飲料", "洗剤", "消耗品"])
            product_name = st.text_input("商品名")
            quantity = st.number_input("数量 (個)", min_value=1, value=1)
            default_date = datetime.now() + timedelta(days=365)
            expiration_date = st.date_input(
                "消費期限",
                value=default_date,
                max_value=datetime.now() + timedelta(days=3650),
            )
            serving_size = st.number_input(
                "一食分単価 (目安)",
                min_value=0.1,
                value=1.0,
                step=0.1,
                help="このアイテムが持つ『標準的な食分の価値』を設定します。",
            )

            if st.button("在庫を登録する"):
                if not product_name.strip():
                    st.warning("商品名を入力してください。")
                else:
                    exp_date_str = expiration_date.strftime("%Y-%m-%d")
                    success = add_item_to_database(
                        category,
                        product_name.strip(),
                        quantity,
                        exp_date_str,
                        serving_size,
                    )
                    if success:
                        st.success(f"✅ {product_name} が正常に登録されました！")
                        st.rerun()

    handle_item_management()


if __name__ == "__main__":
    initialize_database()
    main_app()