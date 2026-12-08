// 出行板块城市地图：地铁线网、站点点选、规划路径高亮
// 依赖 vendor/echarts.min.js 与 static/geo/nanjing.json（均为本地文件，离线可用）
(function () {
    var chartEl = document.getElementById('cityMap');
    if (!chartEl || typeof echarts === 'undefined') return;

    var dataEl = document.getElementById('mapData');
    var hiEl = document.getElementById('mapHighlight');
    if (!dataEl) return;

    var data = JSON.parse(dataEl.textContent);
    var hi = hiEl ? JSON.parse(hiEl.textContent) : null;
    // 兼容旧格式（纯数组）与现在的 {path, bus_hops}
    var highlight = Array.isArray(hi) ? hi : ((hi && hi.path) || []);
    var busHops = (hi && hi.bus_hops) || [];

    var coords = {};
    data.stations.forEach(function (s) { coords[s.name] = s.value; });

    var picked = { origin: '', dest: '' };
    // 从地址栏带入已选站点，地图与下方结果保持一致
    (function initPicked() {
        var q = new URLSearchParams(window.location.search);
        picked.origin = q.get('origin') || '';
        picked.dest = q.get('destination') || '';
    })();
    // 支持 ?station=新街口 直接打开该站的详情面板，方便分享和外部链接
    var presetStation = new URLSearchParams(window.location.search).get('station') || '';
    var originEl = document.getElementById('mapOrigin');
    var destEl = document.getElementById('mapDest');
    var planBtn = document.getElementById('mapPlan');
    var resetBtn = document.getElementById('mapReset');

    // 站点面板：点站点看所属线路、这站能去哪、附近吃什么
    var panel = document.getElementById('stationPanel');
    var spNameEl = document.getElementById('spName');
    var spLinesEl = document.getElementById('spLines');
    var spSpotsEl = document.getElementById('spSpots');
    var spFoodsEl = document.getElementById('spFoods');
    var spCloseEl = document.getElementById('spClose');
    var spOriginEl = document.getElementById('spOrigin');
    var spDestEl = document.getElementById('spDest');
    var activeStation = '';

    var stationByName = {};
    data.stations.forEach(function (s) { stationByName[s.name] = s; });

    var spotsAt = {}, foodsAt = {};
    (data.spots || []).forEach(function (s) {
        var key = s.key || s.station;
        if (!key) return;
        (spotsAt[key] = spotsAt[key] || []).push(s);
    });
    (data.foods || []).forEach(function (f) {
        if (!f.station) return;
        (foodsAt[f.station] = foodsAt[f.station] || []).push(f);
    });

    function linkList(items, hrefPrefix) {
        return items.map(function (it) {
            return '<a href="' + hrefPrefix + it.id + '">' + it.name + '</a>';
        }).join('');
    }

    function showStation(name) {
        var st = stationByName[name];
        if (!st || !panel) return;
        activeStation = name;
        spNameEl.textContent = name;
        spLinesEl.innerHTML = st.lines.map(function (l) {
            return '<span class="sp-line">' + l + '</span>';
        }).join('') + (st.transfer ? '<span class="sp-badge">换乘站</span>' : '');

        var spots = spotsAt[name] || [];
        spSpotsEl.innerHTML = spots.length
            ? '<p class="sp-title">可去景点 · ' + spots.length + '</p><p class="sp-links">' + linkList(spots, '/spot/') + '</p>'
            : '<p class="sp-empty">这站周边暂未收录景点，可点地图上的图钉看详情</p>';

        var foods = foodsAt[name] || [];
        spFoodsEl.innerHTML = foods.length
            ? '<p class="sp-title">附近能吃 · ' + foods.length + '</p><p class="sp-links">' + linkList(foods, '/food/') + '</p>'
            : '<p class="sp-empty">这站周边暂未收录美食</p>';

        spOriginEl.classList.toggle('is-picked', picked.origin === name);
        spDestEl.classList.toggle('is-picked', picked.dest === name);
        panel.hidden = false;
    }

    if (spCloseEl) {
        spCloseEl.addEventListener('click', function () {
            panel.hidden = true;
            activeStation = '';
        });
    }
    if (spOriginEl) {
        spOriginEl.addEventListener('click', function () {
            if (!activeStation) return;
            picked.origin = activeStation;
            if (picked.dest === activeStation) picked.dest = '';
            refreshLabels();
            showStation(activeStation);
        });
    }
    if (spDestEl) {
        spDestEl.addEventListener('click', function () {
            if (!activeStation) return;
            picked.dest = activeStation;
            if (picked.origin === activeStation) picked.origin = '';
            refreshLabels();
            showStation(activeStation);
            if (picked.origin && picked.dest) go();
        });
    }

    // 视野按站点分布收紧，不把整个行政区（南京含高淳溧水、厦门含翔安同安）都画进来
    var lngs = data.stations.map(function (s) { return s.value[0]; });
    var lats = data.stations.map(function (s) { return s.value[1]; });
    var pad = 0.015;
    var bounds = [
        [Math.min.apply(null, lngs) - pad, Math.max.apply(null, lats) + pad],
        [Math.max.apply(null, lngs) + pad, Math.min.apply(null, lats) - pad]
    ];

    // 城市相关：底图文件名与注册名都跟着后端给的城市走
    var cityCode = data.city_code || 'nanjing';
    var geoFile = data.geo_file || 'nanjing.json';
    var mapName = 'city_' + cityCode;
    // 厦门岛东西向窄、南北向长，视野比南京更松散，适当放大并下移
    var isXiamen = cityCode === 'xiamen';

    function refreshLabels() {
        if (originEl) originEl.textContent = picked.origin || '未选择';
        if (destEl) destEl.textContent = picked.dest || '未选择';
    }

    function go() {
        if (!picked.origin || !picked.dest) return;
        window.location.href = '/route/?tab=manual&city=' + (data.city_code || 'nanjing') +
            '&origin=' + encodeURIComponent(picked.origin) +
            '&destination=' + encodeURIComponent(picked.dest);
    }

    function buildChart() {
        // 按设备像素比放大画布再降采样：默认 1x 时线条与圆点会发虚
        var dpr = Math.min(Math.max(window.devicePixelRatio || 1, 2), 3);
        var chart = echarts.init(chartEl, null, { renderer: 'canvas', devicePixelRatio: dpr });
        chartEl.__chart = chart;   // 便于自动化测试取像素坐标
        var option = {
            backgroundColor: 'transparent',
            animationDuration: 600,
            textStyle: { fontFamily: '"PingFang SC","Microsoft YaHei",sans-serif' },
            tooltip: {
                trigger: 'item',
                backgroundColor: 'rgba(255,253,251,0.96)',
                borderColor: '#efe7df',
                borderWidth: 1,
                padding: [8, 12],
                textStyle: { color: '#4f4a46', fontSize: 12 },
                formatter: function (p) {
                    if (p.seriesName === '景点') {
                        var d = p.data || {};
                        var tip = '<b>' + p.name + '</b>';
                        if (d.station) {
                            tip += '<br/>最近地铁站：' + d.station;
                        }
                        if (d.approx) {
                            tip += '<br/><span style="color:#a8867a">位置按最近地铁站标注</span>';
                        }
                        tip += '<br/><span style="color:#a8867a">点击查看景点详情</span>';
                        return tip;
                    }
                    if (p.seriesType === 'scatter') {
                        var lines = (p.data.lines || []).join(' / ');
                        return '<b>' + p.name + '</b>' + (lines ? '<br/>' + lines : '');
                    }
                    return p.seriesName;
                }
            },
            legend: {
                bottom: 0,
                itemWidth: 14,
                itemHeight: 6,
                itemGap: 12,
                icon: 'roundRect',
                textStyle: { color: '#8d857f', fontSize: 11 },
                data: data.lines.map(function (l) { return l.name; }).concat(['景点'])
            },
            geo: {
                map: mapName,
                roam: true,
                scaleLimit: { min: 0.9, max: 8 },
                boundingCoords: bounds,
                layoutCenter: ['50%', isXiamen ? '48%' : '47%'],
                layoutSize: isXiamen ? '126%' : '132%',
                silent: true,
                itemStyle: {
                    areaColor: '#fbf6f0',
                    borderColor: '#ecdfd3',
                    borderWidth: 1
                },
                emphasis: { disabled: true }
            },
            series: []
        };

        // 每条线路一个 lines 系列，图例可单独开关
        data.lines.forEach(function (line) {
            option.series.push({
                name: line.name,
                type: 'lines',
                coordinateSystem: 'geo',
                polyline: true,
                silent: true,
                z: 2,
                data: [{ coords: line.points }],
                lineStyle: {
                    color: line.soft_color,
                    width: 3.4,
                    opacity: 0.95,
                    cap: 'round',
                    shadowColor: 'rgba(255, 253, 251, 0.95)',
                    shadowBlur: 4
                }
            });
        });

        option.series.push({
            name: '站点',
            type: 'scatter',
            coordinateSystem: 'geo',
            z: 5,
            symbolSize: 5,
            data: data.stations.filter(function (s) { return !s.transfer; }),
            itemStyle: { color: '#fffdfb', borderColor: '#c8ab9d', borderWidth: 1.2 },
            emphasis: { scale: 1.6, itemStyle: { borderColor: '#a8867a' } },
            label: {
                show: false,
                position: 'bottom',
                distance: 3,
                formatter: '{b}',
                color: '#9a8b82',
                fontSize: 9
            }
        });

        // 景点打点：图钉浮在站点之上，点击进详情页
        if (data.spots && data.spots.length) {
            option.series.push({
                name: '景点',
                type: 'scatter',
                coordinateSystem: 'geo',
                z: 7,
                symbol: 'pin',
                symbolSize: 13,
                symbolOffset: [0, -8],
                data: data.spots.map(function (s) {
                    // 没有真实坐标、按最近地铁站定位的景点用浅色图钉，和精确位置区分开
                    if (!s.approx) return s;
                    return {
                        id: s.id, name: s.name, value: s.value, approx: true, station: s.station,
                        itemStyle: { color: '#d8c3b6', borderColor: '#fffdfb', borderWidth: 1, opacity: 0.95 }
                    };
                }),
                itemStyle: {
                    color: '#c09280',
                    borderColor: '#fffdfb',
                    borderWidth: 1,
                    opacity: 0.92
                },
                emphasis: {
                    scale: 1.25,
                    itemStyle: { color: '#8f6152' },
                    label: {
                        show: true,
                        position: 'top',
                        distance: 4,
                        formatter: '{b}',
                        color: '#6f5347',
                        fontSize: 11,
                        fontWeight: 600
                    }
                }
            });
        }

        option.series.push({
            name: '枢纽站',
            type: 'scatter',
            coordinateSystem: 'geo',
            z: 7,
            symbolSize: 9,
            data: (function () {
                var HUB = ['新街口', '南京站', '南京南站', '夫子庙'];
                return data.stations.filter(function (s) {
                    return s.transfer && HUB.indexOf(s.name) >= 0;
                });
            })(),
            itemStyle: { color: '#fffdfb', borderColor: '#8f6152', borderWidth: 2 },
            emphasis: { scale: 1.4 },
            // 枢纽站常显站名，给缩小状态一个参照物；放大后所有站名一起出现
            label: {
                show: true,
                position: 'bottom',
                distance: 4,
                formatter: '{b}',
                color: '#6f625b',
                fontSize: 10,
                fontWeight: 600
            }
        });

        option.series.push({
            name: '换乘站',
            type: 'scatter',
            coordinateSystem: 'geo',
            z: 6,
            symbolSize: 9,
            data: data.stations.filter(function (s) { return s.transfer; }),
            itemStyle: { color: '#fffdfb', borderColor: '#a8867a', borderWidth: 1.8 },
            emphasis: { scale: 1.4, itemStyle: { color: '#f8e9e2' } },
            // 换乘站常显站名，其余站在点击后的面板里看；放大后所有站名一起出现
            label: {
                show: false,
                position: 'bottom',
                distance: 3,
                formatter: '{b}',
                color: '#8d857f',
                fontSize: 9
            }
        });

        // 规划结果高亮
        var hiPoints = highlight.map(function (n) { return coords[n]; }).filter(Boolean);
        if (hiPoints.length > 1) {
            option.series.push({
                name: '本次路线',
                type: 'lines',
                coordinateSystem: 'geo',
                polyline: true,
                silent: true,
                z: 8,
                data: [{ coords: hiPoints }],
                lineStyle: {
                    color: '#8f6152',
                    width: 5.5,
                    opacity: 1,
                    cap: 'round',
                    
                }
            });
            // 公交换乘段：地图上是地铁线网，公交段用虚线弧线连，避免被误认为地铁
            if (busHops.length) {
                option.series.push({
                    name: '公交换乘段',
                    type: 'lines',
                    coordinateSystem: 'geo',
                    polyline: true,
                    silent: true,
                    z: 8,
                    data: busHops.map(function (h) {
                        return { coords: [coords[h[0]], coords[h[1]]] };
                    }).filter(function (d) { return d.coords[0] && d.coords[1]; }),
                    lineStyle: {
                        color: '#8f6152',
                        width: 2.4,
                        opacity: 0.8,
                        type: 'dashed',
                        curveness: 0.18
                    }
                });
            }

            option.series.push({
                name: '本次途经站点',
                type: 'scatter',
                coordinateSystem: 'geo',
                silent: true,
                z: 9,
                symbolSize: 8,
                data: highlight.map(function (n) {
                    return coords[n] ? { name: n, value: coords[n] } : null;
                }).filter(Boolean),
                itemStyle: { color: '#8f6152', borderColor: '#fffdfb', borderWidth: 2 }
            });
            // 起点、终点单独标注，避免淹没在途经站点里
            [
                { name: highlight[0], text: '起 ' + highlight[0], color: '#8f6152', pos: 'left' },
                { name: highlight[highlight.length - 1], text: highlight[highlight.length - 1] + ' 终', color: '#6f8f7c', pos: 'right' }
            ].forEach(function (pin) {
                if (!coords[pin.name]) return;
                option.series.push({
                    name: 'pin',
                    type: 'scatter',
                    coordinateSystem: 'geo',
                    silent: true,
                    z: 10,
                    symbolSize: 12,
                    data: [{ name: pin.name, value: coords[pin.name] }],
                    itemStyle: { color: pin.color, borderColor: '#fffdfb', borderWidth: 2 },
                    label: {
                        show: true,
                        formatter: pin.text,
                        position: pin.pos,
                        distance: 7,
                        color: pin.color,
                        fontSize: 12,
                        fontWeight: 600
                    }
                });
            });
        }

        chart.setOption(option);

        // 多个景点共用同一个最近站点时会完全重叠，按像素把一个点上的图钉散成小圆环
        var spotBase = (data.spots || []).slice();
        function fanOutSpots() {
            if (!spotBase.length) return;
            var groups = {};
            spotBase.forEach(function (s, i) {
                var key = s.value[0].toFixed(5) + ',' + s.value[1].toFixed(5);
                (groups[key] = groups[key] || []).push(i);
            });
            var next = spotBase.map(function (s) {
                return { id: s.id, name: s.name, value: s.value.slice(), approx: s.approx, station: s.station };
            });
            Object.keys(groups).forEach(function (key) {
                var idx = groups[key];
                if (idx.length < 2) return;
                var center = chart.convertToPixel({ geoIndex: 0 }, spotBase[idx[0]].value);
                if (!center) return;
                var r = 10 + idx.length * 1.6;
                idx.forEach(function (i, k) {
                    var ang = (Math.PI * 2 * k) / idx.length - Math.PI / 2;
                    var px = [center[0] + r * Math.cos(ang), center[1] + r * Math.sin(ang) * 0.85];
                    var ll = chart.convertFromPixel({ geoIndex: 0 }, px);
                    if (ll) next[i].value = ll;
                });
            });
            chart.setOption({ series: [{ name: '景点', data: next }] });
        }
        fanOutSpots();

        chart.on('click', function (p) {
            // 景点图钉直接进详情页，不参与起终点选择
            if (p.seriesName === '景点') {
                var sid = p.data && p.data.id;
                if (sid) window.location.href = '/spot/' + sid;
                return;
            }
            if (p.seriesType !== 'scatter' || p.seriesName === '本次途经站点') return;
            if (p.name) showStation(p.name);
        });

        window.addEventListener('resize', function () {
            chart.resize();
            fanOutSpots();
        });

        // 放大到 1.3 倍以上才铺满站名，否则小图上文字会互相压住
        var labelsOn = false;
        function syncLabels() {
            var opt = chart.getOption();
            var z = (opt.geo && opt.geo[0] && opt.geo[0].zoom) || 1;
            var want = z > 1.3;
            if (want === labelsOn) return;
            labelsOn = want;
            chart.setOption({
                series: [
                    { name: '站点', label: { show: want } },
                    { name: '换乘站', label: { show: want } }
                ]
            });
        }
        chart.on('georoam', syncLabels);

        return chart;
    }

    if (planBtn) planBtn.addEventListener('click', go);
    if (resetBtn) {
        resetBtn.addEventListener('click', function () {
            picked.origin = '';
            picked.dest = '';
            refreshLabels();
        });
    }
    refreshLabels();

    // 先注册本地边界数据再出图；取不到时给出提示，不画半成品
    fetch('/static/geo/' + geoFile)
        .then(function (r) { return r.ok ? r.json() : Promise.reject(new Error('geo')); })
        .then(function (geo) {
            echarts.registerMap(mapName, geo);
            buildChart();
            if (presetStation) showStation(presetStation);
        })
        .catch(function () {
            chartEl.innerHTML = '<p class="map-fallback">地图底图加载失败，可改用下方下拉框选择站点。</p>';
        });
})();