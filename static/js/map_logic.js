document.addEventListener("DOMContentLoaded", function() {
    var mapElement = document.getElementById('map');
    if (!mapElement) return;

    var map = L.map('map').setView([61.1260, 8.5735], 15);
    
    // 🌟 الخريطة الأصلية (OpenStreetMap) الأفضل في التفاصيل
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        maxZoom: 19,
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
    }).addTo(map);

    window.appMapMarkers = {}; 
    var e16Roadblock = null;

    // 1. رسم مناطق الخطر (Risk Zones - المضلعات) إن وجدت
    var rzDataElement = document.getElementById('riskzones-data');
    if (rzDataElement) {
        var riskZones = JSON.parse(rzDataElement.textContent);
        riskZones.forEach(function(zone) {
            var geojsonFeature = JSON.parse(zone.geojson);
            L.geoJSON(geojsonFeature, {
                style: function (feature) {
                    return { color: '#ef4444', fillColor: '#ef4444', fillOpacity: 0.15, weight: 2, dashArray: '5, 5' };
                }
            }).bindPopup(`<div class='text-center'><span class='text-3xl mb-2 block'>🌊</span><b class='text-red-600 text-lg uppercase'>${zone.name}</b><br><span class='text-slate-600 font-bold'>Farenivå: ${zone.level}</span></div>`).addTo(map);
        });
    }

    // 2. رسم المباني (Buildings) وحفظها في الذاكرة
    var bDataElement = document.getElementById('buildings-data');
    if (bDataElement) {
        var buildings = JSON.parse(bDataElement.textContent);
        buildings.forEach(function(b) {
            var bColor = b.is_evacuated ? '#22c55e' : '#ef4444'; // أخضر أو أحمر
            var marker = L.circleMarker([b.lat, b.lon], {
                color: bColor, fillColor: bColor, fillOpacity: 0.9, radius: 12, weight: 3
            }).addTo(map);
            marker.bindPopup(`<b>${b.name}</b><br>Personer: ${b.pop}`);
            window.appMapMarkers[b.id] = marker; // 👈 حفظ المبنى بـ ID لكي نصل إليه لاحقاً
        });
    }

    // 3. رسم المتطوعين (Volunteers)
    var vDataElement = document.getElementById('volunteers-data');
    if (vDataElement) {
        var volunteers = JSON.parse(vDataElement.textContent);
        volunteers.forEach(function(v) {
            var vColor = v.status === 'klar' ? '#22c55e' : (v.status === 'opptatt' ? '#ef4444' : '#eab308');
            var vMarker = L.circleMarker([v.lat, v.lon], {
                color: '#000', fillColor: vColor, fillOpacity: 1.0, radius: 8, weight: 2
            }).addTo(map);
            vMarker.bindPopup(`<b>${v.name}</b><br>${v.vehicle}<br>Status: ${v.status}`);
            window.appMapMarkers[v.id] = vMarker; 
        });
    }

    // 4. 🌟 الدالة العالمية لتحديث الألوان عبر HTMX (هنا يكمن سحر اللون الأخضر)
    window.updateMapColors = function(liveVolunteers, liveBuildings, alertLevel) {
        
        // تحديث ألوان المتطوعين
        if (liveVolunteers) {
            liveVolunteers.forEach(function(v) {
                if (window.appMapMarkers[v.id]) {
                    var newColor = v.status === 'klar' ? '#22c55e' : (v.status === 'opptatt' ? '#ef4444' : '#eab308');
                    window.appMapMarkers[v.id].setStyle({ fillColor: newColor });
                }
            });
        }
        
        // 🌟 تحديث ألوان المباني (تحويل النقطة الحمراء إلى خضراء!)
        if (liveBuildings) {
            liveBuildings.forEach(function(b) {
                if (window.appMapMarkers[b.id]) {
                    var bColor = b.is_evacuated ? '#22c55e' : '#ef4444';
                    window.appMapMarkers[b.id].setStyle({ color: bColor, fillColor: bColor });
                }
            });
        }

        // حاجز طريق E16
        if (alertLevel === 'rød') {
            if (!e16Roadblock) {
                var outerLine = L.polyline([[61.1275, 8.5725],[61.1245, 8.5725]], {color: 'black', weight: 10}).addTo(map);
                var innerLine = L.polyline([[61.1275, 8.5725],[61.1245, 8.5725]], {color: 'yellow', dashArray: '10, 15', weight: 6}).addTo(map);
                e16Roadblock = L.layerGroup([outerLine, innerLine]).addTo(map);
            }
        } else {
            if (e16Roadblock) {
                map.removeLayer(e16Roadblock);
                e16Roadblock = null;
            }
        }
    };
});