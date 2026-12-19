# StructLab — 二維桁架分析與設計最佳化

教育性期末加分專題。預設繁體中文、可切換英文。採用一般理想鉸接、線彈性、小變形二維桁架模型；不可用於實際設計認證。所有資料由數值模擬產生，並非實測資料。

## Windows 執行方式
在 VS Code / Codex 開啟本資料夾，終端機執行：
```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m unittest -v
.venv\Scripts\python.exe -m streamlit run app.py
```

## 檔案
- custom.py：自訂節點、支承、載重及桿件表格轉換與驗證
- test_extensions.py：自訂桁架及移動載重包絡測試
- app.py：Streamlit 繁中／英文網站初版
- structural.py：直接勁度法、圓管斷面、橋型生成、自重、應力、理想 Euler 挫屈
- study.py：參數掃描、限制條件篩選、重量－位移 Pareto 前緣（相同目標值保留一個代表解）
- test_structural.py：手算對照、反力與力矩平衡、不穩定結構、設計掃描
- demo_simulations.csv：600 筆實際執行之模擬結果
- requirements.txt：部署依賴

## 測試結果與示例
四個 unittest 測試均通過（橋型測試遍歷 4 種橋型、3 種節間數、2 種自重開關，共 24 組）。
三角形案例 A(0,0), B(6,0), C(3,4)，C 向下 100 kN，EA=1e9 N，不含自重：
反力 (0,50,50) kN；軸力 (37.5,-62.5,-62.5) kN；自由位移 (0.225,0.1125,-0.475) mm。

600 筆模擬：30 m 跨度、E=200 GPa、ρ=7850 kg/m³、fy=250 MPa、跨中 100 kN、含桿件自重、無額外均布載重、容許位移 60 mm、應力安全係數 1.5、Euler 安全係數 2、K=1。橋型 4 種，橋高 3–7 m，節間 4/6/8，外徑 180/220/250/300/350 mm，管厚 8/12 mm。600 筆全部求解成功，597 筆符合簡化限制、14 個代表性 Pareto 點。最輕可行方案 Warren，H=4 m，n=4，D=180 mm，t=8 mm，質量 3270.018 kg，最大垂直位移 12.870 mm。不是全域最優或實際工程認證。

## v0.3 操作

- [公開網站](https://structlab-kyle12.streamlit.app/) 與 [GitHub](https://github.com/C-Kyle12/StructLab)。
- 自訂桁架可在畫布新增及拖曳節點、連接桿件、設定支承與節點力，並匯出 CSV。模型在目前連線中保留。
- 移動載重執行單一集中載重的準靜態掃描，提供位移、使用率及軸力包絡。
- 側欄可切換中英文。右上角 ⋮ 選單可切換淺色／深色，使用 Streamlit 原生主題。
- `editor/` 包含畫布元件與 JavaScript 測試。`.streamlit/config.toml` 定義淺色及深色配色。
- 自訂模型共用圓管斷面，最多 100 節點與 400 桿件。移動載重不包含動力效應。所有結果僅供教育及概念設計。
