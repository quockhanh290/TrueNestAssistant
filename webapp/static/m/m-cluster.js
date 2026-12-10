/* MMAP 10/12/2026: gom cụm đơn giản cho bản đồ trang /m/<tên>. Hàm thuần, không đụng DOM, không đụng Google, không thư viện ngoài.
 * Chiếu (lat, lng) sang điểm ảnh của lưới Web Mercator ở mức phóng z, chia lưới ô cell px; căn cùng một ô là một cụm.
 * Từ mức maxZoom trở lên không gom nữa (mỗi căn một vòng). Thứ tự căn trong cụm giữ thứ tự đầu vào, nên kết quả ổn định. */
(function (root) {
  'use strict';
  var CELL_PX = 56;
  var MAX_ZOOM = 15;

  function project(lat, lng, z) {
    var scale = 256 * Math.pow(2, z);
    var siny = Math.min(Math.max(Math.sin(lat * Math.PI / 180), -0.9999), 0.9999);
    return { x: (lng + 180) / 360 * scale, y: (0.5 - Math.log((1 + siny) / (1 - siny)) / (4 * Math.PI)) * scale };
  }

  /** cluster(points, zoom, cell, maxZoom): points = [{lat, lng}], tra ve [{lat, lng, members: [chi so]}] (chi so vao points). */
  function cluster(points, zoom, cell, maxZoom) {
    var size = cell || CELL_PX, cap = maxZoom || MAX_ZOOM, out = [], buckets = {}, order = [], i;
    for (i = 0; i < points.length; i++) {
      if (zoom >= cap) { out.push({ lat: points[i].lat, lng: points[i].lng, members: [i] }); continue; }
      var p = project(points[i].lat, points[i].lng, zoom);
      var key = Math.floor(p.x / size) + ':' + Math.floor(p.y / size);
      if (!buckets[key]) { buckets[key] = []; order.push(key); }
      buckets[key].push(i);
    }
    order.forEach(function (key) {
      var members = buckets[key], lat = 0, lng = 0;
      members.forEach(function (m) { lat += points[m].lat; lng += points[m].lng; });
      out.push({ lat: lat / members.length, lng: lng / members.length, members: members });
    });
    return out;
  }

  root.MMapCluster = { cluster: cluster, project: project, CELL_PX: CELL_PX, MAX_ZOOM: MAX_ZOOM };
})(typeof window !== 'undefined' ? window : this);
