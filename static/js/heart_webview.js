let chart
const times = [], values = []
const app = new Vue({
    el: '#app',
    data: {
        dataLoaded:false, tableData:[], multipleSelection:[], loading:false,
        heartNum:0, minHeartNum:0, maxHeartNum:0, count:0,
        form:{port:8888}, formConfig:{uuid:''}, connected:false, obs:false,
        searchLoading:false, connectLoading:false, stopConnectLoading:false,
        startServerLoading:false, stopServerLoading:false
    },
    computed: {
        visibleConnect(){return this.connected?'none':''},
        visibleStopConnect(){return this.connected?'':'none'},
        visibleStartServer(){return this.obs?'none':''},
        visibleStopServer(){return this.obs?'':'none'},
        desc(){return 'http://localhost:'+this.form.port}
    },
    methods: {
        rowStyle(){return 'text-align:center'},
        handleSelectionChange(rows){this.multipleSelection=rows},
        handleClickTab(){this.$nextTick(()=>this.drawChart())},
        async copy(url){
            try {await navigator.clipboard.writeText(url); this.$message.success('已复制')}
            catch {this.$message.error('请手动复制地址')}
        },
        async run(action, args=[], flag){
            if(flag) this[flag]=true
            try {
                const result=await pywebview.api.request(action,args)
                if(result.error) throw Error(result.error)
                return result.data
            } catch(e){this.$message.error(e.message); return false}
            finally {if(flag) this[flag]=false}
        },
        async handleSearch(){
            this.tableData=await this.run('scan',[],'searchLoading') || []
            if(!this.tableData.length) this.$message.warning('未发现设备，请检查蓝牙和手环广播')
        },
        async handleConnect(){
            if(this.multipleSelection.length!==1) return this.$message.warning('请选择一个设备')
            const result=await this.run('connect',[this.multipleSelection[0].address,this.formConfig.uuid],'connectLoading')
            if(result!==false){this.connected=true; this.$message.success('蓝牙已连接')}
        },
        async stopConnect(){
            if(await this.run('disconnect',[],'stopConnectLoading')!==false) this.connected=false
        },
        async startServer(){
            if(await this.run('start',[this.form.port],'startServerLoading')!==false){
                this.obs=true
                this.$message.success('OBS 服务已启动')
            }
        },
        async stopServer(){
            if(await this.run('stop',[],'stopServerLoading')!==false) this.obs=false
        },
        onSubmitConfig(){return this.config({uuid:this.formConfig.uuid,port:this.form.port})},
        onBackConfig(){return this.config({})},
        async config(change){
            try {
                const cfg=await pywebview.api.settings(change)
                this.formConfig.uuid=cfg.uuid
                this.form.port=cfg.port
                if(change) this.$message.success('设置已保存，UUID 在下次连接生效')
            }catch(e){this.$message.error('无法读取或保存设置，请检查 UUID 和端口')}
        },
        drawChart(){
            if(!this.$refs.chart || !this.$refs.chart.clientWidth) return
            if(!chart){
                chart=echarts.init(this.$refs.chart)
                new ResizeObserver(([entry])=>{
                    if(entry.contentRect.width && entry.contentRect.height) chart.resize()
                }).observe(this.$refs.chart)
            }
            chart.setOption({animation:false,
                grid:{left:16,right:36,top:20,bottom:8,containLabel:true},
                xAxis:{type:'category',data:times,axisLabel:{hideOverlap:true}},yAxis:{type:'value'},
                series:[{type:'line',data:values,color:'#e61919',areaStyle:{opacity:0.2}}]})
        },
        async poll(){
            const state=await this.run('state')
            if(!state) return
            if(this.connected && !state.connected && !this.stopConnectLoading) this.$message.warning('蓝牙已断开')
            this.connected=state.connected
            this.obs=state.obs
            if(this.count!==state.count){
                this.count=state.count
                this.heartNum=state.value
                this.maxHeartNum=state.maxValue
                this.minHeartNum=state.minValue
                if(!state.count){times.length=values.length=0}
                else {
                    times.push(new Date().toLocaleTimeString())
                    values.push(state.value)
                    if(values.length>600){times.shift(); values.shift()}
                }
                this.drawChart()
            }
            setTimeout(()=>this.poll(),250)
        }
    }
})
window.addEventListener('pywebviewready',async ()=>{
    await app.config(null)
    app.poll()
    window.ready=true
})
