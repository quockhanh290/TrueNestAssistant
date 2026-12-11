/* MMAP 10/12/2026: gom cụm đơn giản cho bản đồ trang /m/<tên>. Hàm thuần, không đụng DOM, không đụng Google, không thư viện ngoài.
 * Chiếu (lat, lng) sang điểm ảnh Web Mercator ở mức phóng z; căn gần tâm một nhóm (tính theo bán kính vòng) nhập nhóm đó (seeds).
 * Không còn chia ô lưới: ô lưới cắt đôi hai căn sát nhau một cách ngẫu nhiên (Khanh hỏi 10/12 «vòng có số khác gì vòng không số»).
 * Căn cùng phường có vòng 1 km trùng nhau nên ở mọi mức phóng vẫn là một nhóm; chạm nhóm thì danh sách căn hiện dưới bản đồ. */
(function (root) {
  'use strict';

  function project(lat, lng, z) {
    var scale = 256 * Math.pow(2, z);
    var siny = Math.min(Math.max(Math.sin(lat * Math.PI / 180), -0.9999), 0.9999);
    return { x: (lng + 180) / 360 * scale, y: (0.5 - Math.log((1 + siny) / (1 - siny)) / (4 * Math.PI)) * scale };
  }

  /** seeds(points, zoom): points = [{lat, lng, r (m)}]. Gom tham lam theo hat nhan: lan luot tung can, nhap vao nhom co tam (can dau
   *  tien cua nhom) gan nhat neu khoang cach tren man hinh < max(MIN_PX, 0.6 * (r_tam + r_can) doi ra px); khong thi lap nhom moi.
   *  Khong lan day chuyen (chi so voi tam nhom). Tra ve [{lat, lng, r, members}]: lat/lng/r cua can tam. */
  var MIN_PX = 44;
  function seeds(points, zoom) {
    var out = [];
    points.forEach(function (pt, i) {
      var p = project(pt.lat, pt.lng, zoom), mpp = 156543.03392 * Math.cos(pt.lat * Math.PI / 180) / Math.pow(2, zoom);
      var best = null, bestD = Infinity;
      out.forEach(function (g) {
        var d = Math.sqrt((g.px.x - p.x) * (g.px.x - p.x) + (g.px.y - p.y) * (g.px.y - p.y));
        var lim = Math.max(MIN_PX, 0.6 * ((g.r || 0) + (pt.r || 0)) / mpp);
        if (d < lim && d < bestD) { best = g; bestD = d; }
      });
      if (best) best.members.push(i);
      else out.push({ lat: pt.lat, lng: pt.lng, r: pt.r || 0, px: p, members: [i] });
    });
    return out;
  }

  root.MMapCluster = { seeds: seeds, project: project, MIN_PX: MIN_PX };
})(typeof window !== 'undefined' ? window : this);
