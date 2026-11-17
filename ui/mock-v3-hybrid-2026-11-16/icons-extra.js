/* Bieu tuong bo sung (id x-*). Nap bang JS vi file:// khong <use> duoc sprite ngoai. */
(function(){var p={
chart:'M4 20V10M10 20V4M16 20v-7M22 20H2',
building:'M5 21V5a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v16M17 9h2a2 2 0 0 1 2 2v10M3 21h18M9 8h4M9 12h4M9 16h4',
users:'M9 11a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7zM2.5 20a6.5 6.5 0 0 1 13 0M16 4.5a3.5 3.5 0 0 1 0 6.5M18 14a6 6 0 0 1 3.5 6',
user:'M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM4.5 21a7.5 7.5 0 0 1 15 0',
gear:'M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM12 3v2.5M12 18.5V21M3 12h2.5M18.5 12H21M5.6 5.6l1.8 1.8M16.6 16.6l1.8 1.8M5.6 18.4l1.8-1.8M16.6 7.4l1.8-1.8',
edit:'M4 20h4l10-10-4-4L4 16v4zM13 7l4 4',
send:'M21 3L3 10.5l7 2.5 2.5 7L21 3zM10 13l11-10',
search:'M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14zM20 20l-4-4',
plus:'M12 5v14M5 12h14',
arrow:'M5 12h14M13 6l6 6-6 6',
cal:'M5 5h14a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2zM3 10h18M8 3v4M16 3v4'};
var h='<svg xmlns="http://www.w3.org/2000/svg" style="display:none">';
for(var k in p)h+='<symbol id="x-'+k+'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="'+p[k]+'"/></symbol>';
h+='</svg>';
function go(){if(document.getElementById('x-chart'))return;document.body.insertAdjacentHTML('afterbegin',h);}
if(document.body)go();else document.addEventListener('DOMContentLoaded',go);})();
