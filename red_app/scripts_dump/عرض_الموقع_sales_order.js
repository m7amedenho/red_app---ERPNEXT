frappe.ui.form.on('Sales Order', {
    // 1. الحدث ده بيشتغل أول ما تفتح الفاتورة (عشان يعالج الفواتير القديمة والمسودات)
    refresh: function(frm) {
        // بنشغل الكود لو فيه رابط موجود، بس الخريطة لسه فاضية
        if (frm.doc.custom_location_url && !frm.doc.custom_location_map) {
            extract_and_set_location(frm);
        }
    },
    
    // 2. الحدث ده بيشتغل لما تعدل أو تنسخ رابط جديد في الحقل
    custom_location_url: function(frm) {
        extract_and_set_location(frm);
    }
});

function extract_and_set_location(frm) {
    if (frm.doc.custom_location_url) {
        let url = frm.doc.custom_location_url;
        let regex = /q=(-?\d+\.\d+),(-?\d+\.\d+)/;
        let match = url.match(regex);

        if (match && match.length === 3) {
            let lat = parseFloat(match[1]); // خط العرض
            let lon = parseFloat(match[2]); // خط الطول

            let geojson = {
                "type": "FeatureCollection",
                "features": [
                    {
                        "type": "Feature",
                        "properties": {},
                        "geometry": {
                            "type": "Point",
                            "coordinates": [lon, lat] 
                        }
                    }
                ]
            };

            // وضع القيمة في حقل الخريطة
            frm.set_value('custom_location_map', JSON.stringify(geojson));
            
            // إضافة هامة جداً: إجبار حقل الخريطة على التحديث عشان تظهر فوراً
            frm.refresh_field('custom_location_map');
            
        } else {
            console.log('صيغة الرابط لا تحتوي على إحداثيات واضحة.');
        }
    }
}
