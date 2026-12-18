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

## Codex 接手指令
先安裝依賴，執行 unittest，啟動 Streamlit。優先以瀏覽器實測繁中／英文切換、各頁面、載重位置、圖表、CSV 下載、參數調整後結果失效與重新執行、設計最佳方案及理論驗證頁。確認介面空白／錯誤狀態、手機尺寸和執行時間。不要改動已驗證的力學公式除非增加對應測試。接著將專案上傳使用者 GitHub 並部署到 Streamlit Community Cloud（入口 app.py）。由使用者完成登入／授權，驗證公開 URL 可在無登入瀏覽器開啟。最後依實際網站操作及 demo_simulations.csv 撰寫 A4 摘要和三分鐘展示稿。

## 尚未完成
目前執行環境沒有 Streamlit、Plotly；app.py 已通過 Python 語法檢查，但尚未實際啟動或瀏覽器測試。尚未部署公開網址。資料表欄位使用英文工程識別名稱，CSV 同樣使用英文。切換語言及跨頁參數保存需要實際 UI 驗證。第一版僅支援共用圓形中空管斷面，尚未加入不同桿件群組斷面、其他斷面、移動載重包絡、可靠度或自由建模。Warren+ 以帶豎桿的下弦分節模型呈現；橋型為理想化矩形或三角化模板。桿件質量不含橋面板、接頭及平面外支撐。非節點載重以相鄰下弦節點等效分配，並非局部梁彎曲分析。
