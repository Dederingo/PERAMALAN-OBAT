import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from io import BytesIO
# =========================
# CONFIG HALAMAN
# =========================
st.set_page_config(
    page_title="Forecasting",
    layout="wide"
)

# =========================
# CSS CUSTOM
# =========================
st.markdown("""
<style>

.stApp {
    background-color: #fff7ed;
}

.main-title {
    text-align: center;
    font-size: 42px;
    font-weight: 700;
    margin-top: 10px;
    margin-bottom: 30px;
}

.card {
    background: white;
    padding: 30px;
    border-radius: 14px;
    box-shadow: 0 2px 10px rgba(0,0,0,0.06);
    margin-bottom: 25px;
}

.info-card {
    background: white;
    padding: 20px;
    border-radius: 12px;
    border-left: 5px solid #f97316;
    box-shadow: 0 2px 8px rgba(0,0,0,0.05);
    margin-bottom: 25px;
}

.section-title {
    color: #f97316;
}
    font-size: 24px;
    font-weight: bold;
    margin-bottom: 20px;
}

.metric-box {
    padding: 10px 0;
    border-bottom: 1px solid #ddd;
}

.metric-label {
    color: #666;
    font-size: 13px;
    font-weight: 600;
}


.metric-value {
    color: #f97316;
}
    font-size: 20px;
    font-weight: bold;
}

</style>
""", unsafe_allow_html=True)

# =========================
# TITLE
# =========================
st.markdown(
    "<div class='main-title'>📊 Forecasting</div>",
    unsafe_allow_html=True
)

# =========================
# CARD UPLOAD
# =========================
with st.container():

    st.markdown("<div class='card'>", unsafe_allow_html=True)

    st.subheader("Upload File Excel")

    periode_prediksi = int(st.number_input(
    "Peramalan berapa periode",
    min_value=1,
    value=1
))

    uploaded_file = st.file_uploader(
        "Pilih File",
        type=["xlsx", "xls", "csv"]
    )

    st.markdown("</div>", unsafe_allow_html=True)

# =========================
# PROSES FILE
# =========================
if uploaded_file is not None:

    try:

        # =========================
        # BACA FILE
        # =========================
        if uploaded_file.name.endswith(".csv"):
            df = pd.read_csv(uploaded_file)
        else:
            df = pd.read_excel(uploaded_file)

            # hapus baris kosong
            df.dropna(how='all', inplace=True)

            # hapus header ganda
            df = df.iloc[1:].reset_index(drop=True)

        # =========================
        # DETEKSI KOLOM
        # =========================
        periode_col = df.columns[0]

        penjualan_col = None

        for col in df.columns:
            nama = str(col).lower()

            if (
                "penjualan" in nama
                or "aktual" in nama
                or "jumlah" in nama
                or "data" in nama
            ):
                penjualan_col = col
                break

        if penjualan_col is None:
            penjualan_col = df.columns[1]

        # =========================
        # DATA AKTUAL
        # =========================
        actual = pd.to_numeric(
            df[penjualan_col],
            errors='coerce'
        )
        st.write("CHEN STANDAR")
         # =========================
        # FTS CHEN STANDAR
        # =========================
        import math

        clean = actual.dropna()

        N = len(clean)

        min_val = clean.min()
        max_val = clean.max()

        # =========================
        # JUMLAH INTERVAL
        # =========================
        num_intervals = int(
            round(1 + 3.3 * np.log10(N))
        )

        # =========================
        # MEMBENTUK INTERVAL
        # =========================
        interval_size = (
            max_val - min_val
        ) / num_intervals

        intervals = [
            (
                min_val + i * interval_size,
                min_val + (i + 1) * interval_size
            )
            for i in range(num_intervals)
        ]

        intervals[-1] = (
            intervals[-1][0],
            max_val
        )

        # =========================
        # MEDIAN INTERVAL
        # =========================
        median_values = []

        for lower, upper in intervals:

            median_values.append(
                (lower + upper) / 2
            )

        # =========================
        # FUZZIFIKASI
        # =========================
        fuzzy_labels = []

        for value in actual:

            fuzzy_state = None

            for i, (lower, upper) in enumerate(intervals):

                if i < len(intervals) - 1:

                    if value >= lower and value < upper:

                        fuzzy_state = f"A{i+1}"
                        break

                else:

                    if value >= lower and value <= upper:

                        fuzzy_state = f"A{i+1}"
                        break

            fuzzy_labels.append(
                fuzzy_state
            )

        df["Fuzzifikasi"] = fuzzy_labels

        # =========================
        # FLR
        # =========================
        flr_list = []

        for i in range(len(df) - 1):

            current_state = df.iloc[i]["Fuzzifikasi"]

            next_state = df.iloc[i + 1]["Fuzzifikasi"]

            flr_list.append(
                f"{current_state} -> {next_state}"
            )

        # =========================
        # FLRG
        # =========================
        flrg = {}

        for flr in flr_list:

            current_state, next_state = flr.split(
                " -> "
            )

            if current_state not in flrg:

                flrg[current_state] = []

            if next_state not in flrg[current_state]:

                flrg[current_state].append(
                    next_state
                )

        # =========================
        # MIDPOINT
        # =========================
        state_midpoint = {}

        for i in range(len(median_values)):

            state_midpoint[f"A{i+1}"] = (
                median_values[i]
            )

        # =========================
        # DEFUZZIFIKASI CHEN
        # =========================
        defuzzifikasi = {}

        for state in flrg:

            next_states = flrg[state]

            total = 0

            for s in next_states:

                total += state_midpoint[s]

            defuzzifikasi[state] = round(
                total / len(next_states),
                2
            )

        # =========================
        # HASIL PREDIKSI
        # =========================
        prediksi = [None]

        for i in range(1, len(df)):

            fuzzy_sebelumnya = (
                df.iloc[i - 1]["Fuzzifikasi"]
            )

            if fuzzy_sebelumnya in defuzzifikasi:

                hasil_prediksi = (
                    defuzzifikasi[
                        fuzzy_sebelumnya
                    ]
                )

            else:

                hasil_prediksi = None

            prediksi.append(
                hasil_prediksi
            )

        df["Hasil Prediksi"] = prediksi

        # =========================
        # MSE
        # =========================
        squared_errors = []

        for i in range(1, len(df)):

            aktual = df[penjualan_col].iloc[i]

            forecast = df["Hasil Prediksi"].iloc[i]

            if pd.isna(forecast):
                continue

            sq_error = (aktual - forecast) ** 2

            squared_errors.append(sq_error)

        if len(squared_errors) > 0:

            MSE = sum(squared_errors) / len(squared_errors)

        else:

            MSE = 0


        # =========================
        # MAPE
        # =========================
        ape_list = []

        for i in range(1, len(df)):

            aktual = df[penjualan_col].iloc[i]

            forecast = df["Hasil Prediksi"].iloc[i]

            if pd.isna(forecast):
                continue

            ape = abs(aktual - forecast) / aktual

            ape_list.append(ape)

        if len(ape_list) > 0:

            mape = (sum(ape_list) / len(ape_list)) * 100

        else:

            mape = 0


        # =========================
        # FUTURE FORECAST
        # =========================
        last_value = actual.dropna().iloc[-1]

        future_rows = []

        seed = last_value

        for i in range(periode_prediksi):

            fuzzy_state = None

            for j, (lower, upper) in enumerate(intervals):

                if j < len(intervals) - 1:

                    if seed >= lower and seed < upper:
                        fuzzy_state = f"A{j+1}"
                        break

                else:

                    if seed >= lower and seed <= upper:
                        fuzzy_state = f"A{j+1}"
                        break

            if fuzzy_state in defuzzifikasi:

                next_forecast = defuzzifikasi[fuzzy_state]

            else:

                if fuzzy_state is not None:
                    next_forecast = state_midpoint[fuzzy_state]
                else:
                    next_forecast = seed

            future_rows.append({
                periode_col: f"Periode {i+1} Berikutnya",
                penjualan_col: np.nan,
                "Hasil Prediksi": round(float(next_forecast), 2)
            })

            seed = next_forecast

        future_df = pd.DataFrame(future_rows)

        final_df = pd.concat(
            [df, future_df],
            ignore_index=True
        )
        # =========================
        # INFO DATA
        # =========================
        st.markdown("""
        <div class='info-card'>
        <div class='section-title'>📋 Informasi Data</div>
        """, unsafe_allow_html=True)

        c1, c2, c3, c4, c5, c6 = st.columns(6)

        c6.markdown(f"""
        <div class='metric-box'>
        <div class='metric-label'>MSE</div>
        <div class='metric-value'>{MSE:.2f}</div>
         </div>
             """, unsafe_allow_html=True)

        c1.markdown(f"""
        <div class='metric-box'>
        <div class='metric-label'>TOTAL DATA</div>
        <div class='metric-value'>{len(final_df)}</div>
        </div>
        """, unsafe_allow_html=True)

        c2.markdown(f"""
        <div class='metric-box'>
        <div class='metric-label'>MIN</div>
        <div class='metric-value'>{clean.min():.2f}</div>
        </div>
        """, unsafe_allow_html=True)

        c3.markdown(f"""
        <div class='metric-box'>
        <div class='metric-label'>MAX</div>
        <div class='metric-value'>{clean.max():.2f}</div>
        </div>
        """, unsafe_allow_html=True)

        c4.markdown(f"""
        <div class='metric-box'>
        <div class='metric-label'>RATA-RATA</div>
        <div class='metric-value'>{clean.mean():.2f}</div>
        </div>
        """, unsafe_allow_html=True)
        c5.markdown(f"""
        <div class='metric-box'>
        <div class='metric-label'>MAPE</div>
        <div class='metric-value'>{mape:.2f}%</div>
        </div>
        """, unsafe_allow_html=True)

                # =========================
        # HASIL PREDIKSI PER MINGGU
        # =========================
        st.markdown("<br>", unsafe_allow_html=True)
        pred_cols = st.columns(min(periode_prediksi, 5))

        for i in range(periode_prediksi):

            nilai_prediksi = future_df["Hasil Prediksi"].iloc[i]

            pred_cols[i % 5].markdown(f"""
            <div class='metric-box'>
            <div class='metric-label'>
            PREDIKSI PERIODE {i+1}
            </div>
            <div class='metric-value'>
            {nilai_prediksi:.2f}
            </div>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("</div>", unsafe_allow_html=True)

        # =========================
        # GRAFIK
        # =========================
        st.markdown("""
        <div class='card'>
        <div class='section-title'>📈 Grafik Hasil Peramalan</div>
        """, unsafe_allow_html=True)

        fig = go.Figure()
        periode_semua = final_df[periode_col].astype(str).tolist()

        fig.add_trace(go.Scatter(
           x=periode_semua,
            y=final_df[penjualan_col],
            mode='lines',
            name='Penjualan'
        ))

        fig.add_trace(go.Scatter(
        x=periode_semua,
        y=final_df["Hasil Prediksi"],
        mode='lines',
        name='Hasil Prediksi'
    ))
        fig.update_layout(
    height=500,
    template='plotly_white',

    xaxis=dict(
        tickmode='linear',     # tampilkan semua label
        tickangle=-80,         # miring seperti punyamu
        tickfont=dict(size=8),
        showgrid=True
    ),

    yaxis=dict(
        showgrid=True
    ),

    legend=dict(
        orientation="h",
        yanchor="bottom",
        y=1.02,
        xanchor="center",
        x=0.5
    )
)

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        st.markdown("</div>", unsafe_allow_html=True)

                # =========================
        # TABEL
        # =========================
        st.markdown("""
        <div class='card'>
        <div class='section-title'>📊 Tabel Hasil Peramalan Penjualan Air Minum Dalam Kemasan</div>
        """, unsafe_allow_html=True)

        tampil_df = final_df.copy()

        # reset index
        tampil_df.reset_index(drop=True, inplace=True)

        # tambah nomor
        tampil_df.insert(0, "No", range(1, len(tampil_df) + 1))

        # tampilkan '-' jika kosong
        tampil_df = tampil_df.fillna("-")
                        # format khusus kolom prediksi
        tampil_df["Hasil Prediksi"] = tampil_df["Hasil Prediksi"].apply(
    lambda x: (
        str(int(x))
        if pd.notnull(x) and float(x).is_integer()
        else round(float(x), 2)
    )
    if x != "-"
    else "-"
)

        st.markdown("""
        <style>
table {
    background-color: white !important;
}

thead th {
    background-color: white !important;
    color: black !important;
    text-align: center !important;
}

tbody td {
    background-color: white !important;
    color: black !important;
}

/* kolom No */
thead th:nth-child(1),
tbody td:nth-child(1) {
    width: 50px !important;
    text-align: center !important;
}

/* header Periode di tengah */
thead th:nth-child(2) {
    text-align: center !important;
}

/* isi Periode tetap kiri */
tbody td:nth-child(2) {
    text-align: left !important;
}

/* Penjualan */
thead th:nth-child(3),
tbody td:nth-child(3) {
    text-align: center !important;
}

/* Hasil Prediksi */
thead th:nth-child(4),
tbody td:nth-child(4) {
    text-align: center !important;
}
</style>
        """, unsafe_allow_html=True)
                        # =========================
        # PAGINATION CLEAN
        # =========================

        rows_per_page = 10

        total_rows = len(tampil_df)

        total_pages = math.ceil(
            total_rows / rows_per_page
        )

        # session state
        if "page" not in st.session_state:
            st.session_state.page = 1

        # =========================
        # DATA HALAMAN
        # =========================
        start_idx = (
            (st.session_state.page - 1)
            * rows_per_page
        )

        end_idx = start_idx + rows_per_page

        page_df = tampil_df.iloc[
            start_idx:end_idx
        ]

        # =========================
        # TABEL
        # =========================
        page_df = tampil_df[
            ["No", periode_col, penjualan_col, "Hasil Prediksi"]
        ].iloc[start_idx:end_idx]

        page_df.columns = [
            "No",
            "Periode",
            "Penjualan",
            "Hasil Prediksi"
        ]

        st.table(page_df)

        # =========================
        # STYLE PAGINATION
        # =========================
        st.markdown("""
        <style>

        div.stButton > button {
    border-radius: 8px;
    height: 42px;
    width: 42px;
    padding: 0;
    margin: 0 1px
}

        </style>
        """, unsafe_allow_html=True)

        # =========================
        # PAGINATION NUMBER
        # =========================
        max_visible = 5

        start_page = max(
            1,
            st.session_state.page - 2
        )

        end_page = min(
            total_pages,
            start_page + max_visible - 1
        )

        if end_page - start_page < max_visible - 1:

            start_page = max(
                1,
                end_page - max_visible + 1
            )

        # container pagination
        pagination = st.container()

        with pagination:

            _, outer_center, _ = st.columns([4,3,4])

        with outer_center:

            cols = st.columns(
                (end_page - start_page + 1) + 2,
                gap=None
            )

            # tombol prev
            with cols[0]:

                if st.button(
                    "«",
                    key="prev_page"
                ):

                    if st.session_state.page > 1:
                        st.session_state.page -= 1

                        st.rerun()

            # nomor halaman
            idx = 1

            for nomor in range(
                start_page,
                end_page + 1
            ):

                with cols[idx]:

                    if st.button(
                        str(nomor),
                        key=f"page_{nomor}"
                    ):

                        st.session_state.page = nomor

                        st.rerun()

                idx += 1

            # tombol next
            with cols[-1]:

                if st.button(
                    "»",
                    key="next_page"
                ):

                    if st.session_state.page < total_pages:
                        st.session_state.page += 1

                        st.rerun()

            # =========================
        # DOWNLOAD EXCEL
        # =========================
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

        output = BytesIO()

        with pd.ExcelWriter(output, engine='openpyxl') as writer:

            tampil_df.to_excel(
                writer,
                index=False,
                sheet_name='Forecasting'
            )

            workbook = writer.book
            worksheet = writer.sheets['Forecasting']

            # =========================
            # STYLE HEADER
            # =========================
            header_fill = PatternFill(
                start_color="2180A3",
                end_color="2180A3",
                fill_type="solid"
            )

            header_font = Font(
                color="FFFFFF",
                bold=True
            )

            center_align = Alignment(
                horizontal="center",
                vertical="center"
            )

            thin = Side(
                border_style="thin",
                color="000000"
            )

            border = Border(
                left=thin,
                right=thin,
                top=thin,
                bottom=thin
            )

            # =========================
            # FORMAT HEADER
            # =========================
            for cell in worksheet[1]:

                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = center_align
                cell.border = border

            # =========================
            # FORMAT ISI TABEL
            # =========================
            for row in worksheet.iter_rows():

                for cell in row:

                    cell.alignment = center_align
                    cell.border = border

            # =========================
            # AUTO WIDTH
            # =========================
            for column_cells in worksheet.columns:

                length = max(
                    len(str(cell.value))
                    if cell.value is not None else 0
                    for cell in column_cells
                )

                worksheet.column_dimensions[
                    column_cells[0].column_letter
                ].width = length + 5

        excel_data = output.getvalue()

        st.download_button(
            label="📥 Download Hasil Peramalan",
            data=excel_data,
            file_name="hasil_forecasting.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

        st.markdown("</div>", unsafe_allow_html=True)
    except Exception as e:

        st.error(f"Error: {e}")



