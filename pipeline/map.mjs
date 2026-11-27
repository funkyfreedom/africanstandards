import fs from 'fs';
import {feature, merge} from 'topojson-client';
import {geoMercator, geoPath} from 'd3-geo';
import countries from 'i18n-iso-countries';
const topo = JSON.parse(fs.readFileSync('node_modules/world-atlas/countries-50m.json'));
const AF = 'DZ AO BJ BW BF BI CV CM CF TD KM CG CD CI DJ EG GQ ER SZ ET GA GM GH GN GW KE LS LR LY MG MW ML MR MU MA MZ NA NE NG RW EH ST SN SC SL SO ZA SS SD TZ TG TN UG ZM ZW'.split(' ');
const geoms = topo.objects.countries.geometries;
const out = {};
const feats = [];
for (const g of geoms) {
  let a2 = g.id ? countries.numericToAlpha2(g.id) : null;
  if (!a2 && g.properties.name === 'Somaliland') a2 = 'SO';
  if (!a2 || !AF.includes(a2)) continue;
  feats.push([a2, g]);
}
// merge Somaliland into Somalia
const byA2 = {};
for (const [a2,g] of feats) (byA2[a2] ||= []).push(g);
const fc = {type:'FeatureCollection', features: Object.entries(byA2).map(([a2,gs]) => ({type:'Feature', id:a2, geometry: gs.length>1? merge(topo, gs) : feature(topo, gs[0]).geometry}))};
for (const f of fc.features) if (f.geometry.type==='MultiPolygon') f.geometry.coordinates = f.geometry.coordinates.filter(poly => poly[0].reduce((a,c)=>a+c[1],0)/poly[0].length > -38);
const W=800,H=860;
const ISL = {CV:[-23.6,15.1], ST:[6.6,0.3], KM:[43.6,-11.9], MU:[57.55,-20.25], SC:[55.45,-4.62]};
const pts = Object.values(ISL).map(c=>({type:'Feature',geometry:{type:'Point',coordinates:c}}));
const proj = geoMercator().fitExtent([[30,20],[W-40,H-20]], {type:'FeatureCollection', features: fc.features.filter(f=>!['CV','MU','SC'].includes(f.id)).concat(pts)});
const path = geoPath(proj).digits ? geoPath(proj).digits(1) : geoPath(proj);
// island states: keep the main island group, then draw the real outline enlarged around its own centre
const KEEPR = {CV: 2.5, ST: 0.6, KM: 1.5, MU: 0.8, SC: 0.6};
const SIZE = {CV: 62, ST: 32, KM: 52, MU: 28, SC: 28};
for (const f of fc.features) {
  if (!ISL[f.id]) { out[f.id] = {d: path(f)}; continue; }
  const [lon, lat] = ISL[f.id];
  let polys = f.geometry.type === 'MultiPolygon' ? f.geometry.coordinates : [f.geometry.coordinates];
  polys = polys.filter(p => { const c = p[0].reduce((a, q) => [a[0] + q[0] / p[0].length, a[1] + q[1] / p[0].length], [0, 0]); return Math.hypot(c[0] - lon, c[1] - lat) <= KEEPR[f.id]; });
  const g = {type: 'Feature', geometry: {type: 'MultiPolygon', coordinates: polys}};
  const OFF = {CV: [12, 0]}; const centre = proj(ISL[f.id]).map((v, i) => v + ((OFF[f.id] || [0, 0])[i]));
  const b = geoPath(proj).bounds(g); const span = Math.max(b[1][0] - b[0][0], b[1][1] - b[0][1]) || 1;
  const k = SIZE[f.id] / span;
  const big = geoMercator().scale(proj.scale() * k).translate([0, 0]);
  const p0 = big([(b[0][0] + b[1][0]) / 2, 0]); // placeholder, replaced below
  const mid = proj.invert([(b[0][0] + b[1][0]) / 2, (b[0][1] + b[1][1]) / 2]);
  const m = big(mid); big.translate([centre[0] - m[0], centre[1] - m[1]]);
  const pth = geoPath(big); const d = pth.digits ? pth.digits(1)(g) : pth(g);
  const bb = geoPath(big).bounds(g);
  out[f.id] = {d, isl: [Math.round(centre[0]), Math.round(centre[1])], box: bb.flat().map(v => Math.round(v))};
}
function geoCentroidSafe(f){ const b=geoPath(proj).bounds(f); return proj.invert([(b[0][0]+b[1][0])/2,(b[0][1]+b[1][1])/2]); }
console.log(Object.keys(out).length, AF.filter(a=>!out[a]));
fs.writeFileSync('africa.json', JSON.stringify(out));
console.log(fs.statSync('africa.json').size);
