<script setup>
    import { ref, nextTick } from 'vue'
    import axios from 'axios'
    import Plotly from 'plotly.js-dist-min'
    
    // --- 狀態管理 ---
    const fileInput = ref(null)
    const isLoading = ref(false)
    const errorMessage = ref('')
    const analysisResult = ref(null)
    
    // --- 核心功能：上傳並分析 ---
    const handleFileUpload = async (event) => {
      const file = event.target.files[0]
      if (!file) return
    
      // 1. 重置狀態
      isLoading.value = true
      errorMessage.value = ''
      analysisResult.value = null
    
      const formData = new FormData()
      formData.append('file', file)
    
      try {
        // 2. 打後端 API
        const res = await axios.post('http://127.0.0.1:8000/analyze/upload', formData, {
          headers: { 'Content-Type': 'multipart/form-data' }
        })
        
        // 3. 拿到數據
        analysisResult.value = res.data
        
        // 4. 【關鍵步驟】先關閉 Loading，讓 v-if="analysisResult && !isLoading" 成立
        // 這樣 HTML 中的 <div id="..."> 才會被 Vue 渲染出來
        isLoading.value = false 
        
        // 5. 等待 Vue 完成 DOM 更新
        await nextTick()
        
        // 6. 延遲 100ms 確保瀏覽器完成渲染，再執行畫圖
        setTimeout(() => {
          // 雙重檢查 ID 是否存在
          const chart1 = document.getElementById('hypnogram-chart')
          const chart2 = document.getElementById('donut-chart')
    
          if (chart1 && chart2) {
              console.log("DOM Found, drawing charts...")
              drawHypnogram(res.data)
              drawDonutChart(res.data)
          } else {
              console.error("Critical Error: Chart containers not found in DOM.")
              errorMessage.value = "圖表容器載入失敗，請重新整理頁面。"
          }
        }, 100)
    
      } catch (error) {
        console.error(error)
        errorMessage.value = error.response?.data?.detail || '上傳失敗，請檢查後端連線。'
        isLoading.value = false
      } finally {
        if (fileInput.value) fileInput.value.value = ''
      }
    }
    
    // --- 圖表 1: 睡眠結構圖 (Hypnogram) ---
    const drawHypnogram = (data) => {
      const xData = data.chart_data.x
      const yData = data.chart_data.y
      
      // 計算 60分鐘 門檻線
      let thresholdLine = []
      let sleepOnsetTime = null
      for (let i = 0; i < yData.length; i++) {
        if (yData[i] !== 'wake') {
          sleepOnsetTime = new Date(xData[i])
          break
        }
      }
    
      if (sleepOnsetTime) {
        const thresholdTime = new Date(sleepOnsetTime.getTime() + 60 * 60000)
        const pad = (n) => n.toString().padStart(2, '0')
        const thresholdStr = 
          `${thresholdTime.getFullYear()}-${pad(thresholdTime.getMonth() + 1)}-${pad(thresholdTime.getDate())} ` +
          `${pad(thresholdTime.getHours())}:${pad(thresholdTime.getMinutes())}:${pad(thresholdTime.getSeconds())}`
        
        thresholdLine = [{
          type: 'line',
          x0: thresholdStr,
          x1: thresholdStr,
          y0: 0, y1: 1, xref: 'x', yref: 'paper',
          line: { color: '#ef4444', width: 2, dash: 'dash' },
          label: { text: '60m Threshold', font: { color: '#ef4444' } }
        }]
      }
    
      const trace = {
        x: xData,
        y: yData,
        mode: 'lines',
        type: 'scatter',
        line: { shape: 'hv', color: '#4ade80', width: 3 },
        name: 'Stage'
      }
    
      const layout = {
        paper_bgcolor: 'rgba(0,0,0,0)',
        plot_bgcolor: 'rgba(255,255,255,0.02)',
        xaxis: { 
          color: '#6b7280', 
          showgrid: true, 
          gridcolor: '#374151',
          tickformat: '%H:%M'
        },
        yaxis: { 
          color: '#9ca3af', 
          gridcolor: '#374151',
          categoryorder: 'array',
          categoryarray: ['deep', 'light', 'rem', 'wake'],
          fixedrange: true
        },
        shapes: thresholdLine,
        margin: { t: 20, r: 20, l: 50, b: 40 },
        showlegend: false
      }
    
      // 使用 ID 繪圖
      Plotly.newPlot('hypnogram-chart', [trace], layout, { responsive: true, displayModeBar: false })
    }
    
    // --- [修正版] 圖表 2: 睡眠組成環形圖 (改為計算持續時間) ---
    const drawDonutChart = (data) => {
        const xData = data.chart_data.x
        const stages = data.chart_data.y
        
        // 1. 初始化分鐘數統計
        const durationMins = { wake: 0, rem: 0, light: 0, deep: 0 }
        let totalMinutes = 0

        // 2. 核心修正：計算時間差 (Duration)
        // 我們遍歷到 "倒數第二筆"，因為每筆資料代表一個階段的"開始"
        // 該階段的持續時間 = 下一筆的時間 - 這一筆的時間
        for (let i = 0; i < xData.length - 1; i++) {
            const currentStage = stages[i]
            
            // 略過未知的 stage
            if (durationMins[currentStage] === undefined) continue

            const t1 = new Date(xData[i]).getTime()
            const t2 = new Date(xData[i+1]).getTime()
            
            // 算出分鐘數
            const diffMins = (t2 - t1) / (1000 * 60)
            
            durationMins[currentStage] += diffMins
            totalMinutes += diffMins
        }

        // 3. 計算百分比 (取整數 Math.round)
        const getPct = (mins) => totalMinutes > 0 ? Math.round((mins / totalMinutes) * 100) : 0
        
        // 4. 計算總時數 (顯示在中間)
        const totalHours = (totalMinutes / 60).toFixed(1)

        const colors = {
            deep: '#a855f7',
            rem: '#4ade80',
            light: '#3b82f6',
            wake: '#f97316'
        }

        const trace = {
            // 這裡改用計算出的分鐘數
            values: [durationMins.light, durationMins.rem, durationMins.deep, durationMins.wake],
            labels: [
                `Light (N2)   ${getPct(durationMins.light)}%`, 
                `REM           ${getPct(durationMins.rem)}%`, 
                `Deep (N3)    ${getPct(durationMins.deep)}%`, 
                `Wake          ${getPct(durationMins.wake)}%`
            ],
            type: 'pie',
            hole: 0.7,
            marker: { colors: [colors.light, colors.rem, colors.deep, colors.wake] },
            textinfo: 'none',
            // Hover 時顯示：階段名稱 + 分鐘數 + 百分比
            hovertemplate: '%{label}<br>%{value} mins<extra></extra>',
            sort: false 
        }

        const layout = {
            paper_bgcolor: 'rgba(0,0,0,0)',
            plot_bgcolor: 'rgba(0,0,0,0)',
            showlegend: true,
            legend: {
            orientation: 'v',
            font: { color: '#e5e7eb', size: 14, family: 'sans-serif' },
            x: 1, y: 0.5, xanchor: 'left',
            traceorder: 'normal',
            itemsizing: 'constant'
            },
            margin: { t: 10, b: 10, l: 0, r: 0 },
            annotations: [
                {
                    font: { size: 12, color: '#9ca3af' },
                    showarrow: false,
                    text: 'Total Sleep',
                    x: 0.5, y: 0.55
                },
                {
                    font: { size: 24, color: '#ffffff', weight: 'bold' },
                    showarrow: false,
                    text: `${totalHours} <span style="font-size: 14px; color: #6b7280;">hrs</span>`,
                    x: 0.5, y: 0.45
                }
            ]
        }

        Plotly.newPlot('donut-chart', [trace], layout, { responsive: true, displayModeBar: false })
    }
    
    // --- 樣式輔助 ---
    const getRiskColor = (level) => {
      if (level === 'High Risk') return 'text-red-500'
      return level === 'Moderate' ? 'text-yellow-400' : 'text-green-400'
    }
    const getRiskBg = (level) => {
      if (level === 'High Risk') return 'border-red-500 bg-red-900/20 shadow-[0_0_15px_rgba(239,68,68,0.3)]'
      if (level === 'Moderate') return 'border-yellow-500 bg-yellow-900/20'
      return 'border-green-500 bg-green-900/20'
    }
    </script>
    
    <template>
      <div class="min-h-screen p-6 font-sans text-gray-200 bg-[#121212]">
        <header class="flex justify-between items-center mb-6 px-2">
          <h1 class="text-2xl font-bold text-gray-100 tracking-tight">Depression Biomarker Dashboard</h1>
          <div class="flex gap-4">
             <label class="cursor-pointer bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-lg text-sm font-medium transition flex items-center gap-2">
              <span>Upload Data</span>
              <input ref="fileInput" type="file" accept=".csv,.json" class="hidden" @change="handleFileUpload" />
            </label>
          </div>
        </header>
    
        <div v-if="errorMessage" class="mb-4 p-4 bg-red-900/50 border border-red-500 text-red-200 rounded">
          {{ errorMessage }}
        </div>
    
        <div v-if="isLoading" class="text-center py-20 text-blue-400 animate-pulse">Processing Data...</div>
    
        <div v-if="!analysisResult && !isLoading" class="text-center py-32 border border-dashed border-gray-800 rounded-xl bg-[#1a1a1a]">
          <p class="text-gray-500">No data loaded. Please upload a CSV or json file.</p>
        </div>
    
        <div v-if="analysisResult && !isLoading" class="grid grid-cols-1 lg:grid-cols-3 gap-6 animate-fade-in">
          
          <div class="lg:col-span-1 flex flex-col gap-6">
            
            <div 
              class="p-6 rounded-xl border-2 flex flex-col justify-center items-center text-center h-[280px] transition-all duration-500 relative overflow-hidden"
              :class="getRiskBg(analysisResult.summary.risk_level)"
            >
              <div class="absolute inset-0 bg-gradient-to-b from-white/5 to-transparent pointer-events-none"></div>
              <div class="flex items-center gap-2 mb-2">
                 <span v-if="analysisResult.summary.risk_level === 'High Risk'" class="text-red-500 text-2xl">⚠️</span>
                 <h2 class="text-gray-300 text-sm font-bold tracking-widest uppercase">REM Latency Risk</h2>
              </div>
              <div class="flex items-baseline gap-1 mt-2">
                <span 
                  class="text-7xl font-bold tracking-tighter drop-shadow-lg"
                  :class="getRiskColor(analysisResult.summary.risk_level)"
                >
                  {{ analysisResult.summary.rem_latency }}
                </span>
                <span class="text-xl text-gray-500 font-medium">mins</span>
              </div>
              <div class="mt-4 px-3 py-1 rounded-full text-xs font-bold border border-white/10 bg-black/30 text-gray-300">
                 Threshold: 60 mins
              </div>
              <div class="mt-6 text-2xl font-bold tracking-wide" :class="getRiskColor(analysisResult.summary.risk_level)">
                {{ analysisResult.summary.risk_level.toUpperCase() }}
              </div>
            </div>
    
            <div class="bg-[#1e1e1e] p-5 rounded-xl border border-gray-800 shadow-lg h-[320px] relative">
              <h3 class="text-gray-400 text-sm font-bold mb-2 ml-1">Sleep Composition</h3>
              <div id="donut-chart" class="w-full" style="height: 100%; min-height: 250px;"></div>
            </div>
          </div>
    
          <div class="lg:col-span-2 bg-[#1e1e1e] p-6 rounded-xl border border-gray-800 shadow-lg flex flex-col">
            <div class="flex justify-between items-center mb-4">
               <h3 class="text-gray-300 font-bold">Sleep Architecture (Hypnogram)</h3>
               <div class="text-xs text-gray-500 bg-gray-800 px-2 py-1 rounded">
                 Onset: {{ analysisResult.summary.sleep_onset }}
               </div>
            </div>
            
            <div class="flex-grow bg-[#151515] rounded-lg border border-gray-800/50 relative overflow-hidden">
               <div id="hypnogram-chart" class="w-full" style="height: 500px;"></div>
            </div>
          </div>
    
        </div>
      </div>
    </template>
    
    <style scoped>
    .animate-fade-in {
      animation: fadeIn 0.6s cubic-bezier(0.16, 1, 0.3, 1);
    }
    @keyframes fadeIn {
      from { opacity: 0; transform: translateY(20px); }
      to { opacity: 1; transform: translateY(0); }
    }
    </style>