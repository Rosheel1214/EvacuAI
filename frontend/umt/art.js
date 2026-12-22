// The campus uses invented classroom coordinates, not a satellite image.
// One tile is drawn once at high resolution. PixiJS handles the camera after that.
export const WIDTH = 1630,
  HEIGHT = 1000;
export function project(x, y, z = 0) {
  return [55 + 0.96 * x + 0.55 * y, 458 - 0.29 * x + 0.63 * y - z];
}
export const elevation = (b) => (b.style === 'mosque' ? 51 : 11 + b.levels * 22);

export function drawCampus(data, plan = false, roofOn = true) {
  const canvas = document.createElement('canvas');
  canvas.width = 2 * WIDTH;
  canvas.height = 2 * HEIGHT;
  const c = canvas.getContext('2d');
  c.scale(2, 2);
  let seed = 22;
  const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  function rect(x, y, w, h, color) {
    c.fillStyle = color;
    c.fillRect(x, y, w, h);
  }
  function oval(x, y, rx, ry, color) {
    c.beginPath();
    c.ellipse(x, y, rx, ry, 0, 0, Math.PI * 2);
    c.fillStyle = color;
    c.fill();
  }
  function line(points, color, width = 1, dash = []) {
    c.beginPath();
    for (const [x, y] of points) c.lineTo(x, y);
    c.strokeStyle = color;
    c.lineWidth = width;
    c.setLineDash(dash);
    c.stroke();
    c.setLineDash([]);
  }
  // Draw on a horizontal surface, or on the south or west face of a building.
  function plane(x, y, z, side, paint) {
    c.save();
    const [a, b] = project(x, y, z);
    if (side === 'south') c.transform(0.96, -0.29, 0, 1, a, b);
    if (side === 'west') c.transform(-0.55, -0.63, 0, 1, a, b);
    if (side === 'flat') c.transform(0.96, -0.29, 0.55, 0.63, a, b);
    paint();
    c.restore();
  }
  function slab(x, y, w, d, z, h, top, left, front) {
    plane(x, y + d, z + h, 'west', () => rect(0, 0, d, h, left));
    plane(x, y + d, z + h, 'south', () => rect(0, 0, w, h, front));
    plane(x, y, z + h, 'flat', () => rect(0, 0, w, d, top));
  }
  function paintRoad(points, w, surface, dashed = false) {
    line(points, '#637e6e', w + 9);
    line(points, '#d3d2b9', w + 6);
    line(points, surface, w);
    if (dashed) line(points, '#f8e7b5', 1.45, [11, 11]);
  }
  function lawn(x, y, w, d) {
    rect(x, y, w, d, '#478e57');
    for (let i = 0; i < 12; i++)
      rect(x + (w * i) / 12, y, w / 12 + 0.2, d, i % 2 ? '#73b65f' : '#7cbc64');
  }
  // Physical proportions below are illustrative. All walkway labels and paths use
  // the same coordinate frame as the model, including the gap by the field.
  const { left, right, centerY, depth, height, opening } = data.solarWalk;
  const back = centerY - depth / 2,
    front = centerY + depth / 2;
  function groundForSolarWalk() {
    // Brick paving on both ends, a brick path to the field, and an access point
    // at each modeled entrance. Keep every support outside the walking line.
    function paving(x, y, w, d) {
      rect(x, y, w, d, '#b79a81');
      c.save();
      c.beginPath();
      c.rect(x, y, w, d);
      c.clip();
      for (let row = 0; row * 4 < d; row++)
        for (let col = x - (row % 2) * 4; col < x + w; col += 8) {
          const colors = ['#d7baa0', '#d5b89d', '#d9bba1', '#cdb397', '#d2b597'];
          rect(col, y + row * 4, 7.8, 3.75, colors[Math.floor(random() * colors.length)]);
        }
      c.restore();
    }
    paving(left - 13, back - 1, right - left + 26, depth + 2);
    paving(opening - 16, front, 32, 38);
    for (const x of [432, 661]) paving(x - 12, 193, 24, back - 193);
    if (roofOn && !plan) {
      rect(left + 6, back + 4, right - left + 2, depth + 3, '#26394c60');
      for (let x = left + 12; x < right; x += 40) rect(x, back + 4, 2, depth + 2, '#26374738');
    }
    for (const [y, gaps] of [
      [back, [432, 661]],
      [front, [opening]],
    ]) {
      for (let x = left; x < right; x += 8) {
        if (gaps.some((g) => Math.abs(x + 4 - g) < 18)) continue;
        const yellow = (x - left) % 16 === 0;
        rect(x, y - 1, 8, 3.5, yellow ? '#c78926' : '#24303c');
        rect(x, y - 2, 8, 2, yellow ? '#fccc4c' : '#3e4a52');
      }
    }
    for (const [x, w] of [
      [left + 1, opening - left - 21],
      [opening + 20, right - opening - 21],
    ]) {
      rect(x, front + 5, w, 15, '#9c8961');
      rect(x, front + 21, w, 6, '#c6ac8b');
    }
    // The field-facing curb continues on either side of the brick crossing.
    for (let x = left; x < right; x += 8) {
      if (Math.abs(x + 4 - opening) < 18) continue;
      const yellow = (x - left) % 16 === 0;
      rect(x, front + 16, 8, 5, yellow ? '#c78b26' : '#1e2633');
      rect(x, front + 16, 8, 2, yellow ? '#ffcf4d' : '#454d57');
    }
    // The posts cast short shadows. They straddle the walk, leaving room beneath.
    for (let x = left + 21; x < right; x += 40) {
      for (const y of [back + 5, front - 5]) {
        line(
          [
            [x, y],
            [x + 15, y + 6],
          ],
          '#192f4348',
          2,
        );
        oval(x, y + 1, 5, 3, '#172e4134');
      }
    }
  }
  function truss(x, y) {
    slab(x - 3.5, y - 3, 7, 6, 0, 3, '#d7d4be', '#938575', '#b3a797');
    for (const side of [-1, 1]) {
      const a = project(x, y, 3),
        b = project(x + side * 16, y, height - 2);
      line([a, b], '#0c2a46', 3.8);
      line(
        [
          [a[0] - 0.65, a[1]],
          [b[0] - 0.65, b[1]],
        ],
        '#366590',
        1.3,
      );
    }
    const a = project(x - 20, y, height - 1),
      b = project(x + 20, y, height - 1);
    line([a, b], '#12354f', 2.4);
  }
  function solarRoof() {
    const z = height;
    slab(left, back, right - left, depth, z, 3, '#213e62', '#18314d', '#0d2c51');
    plane(left, back, z + 3, 'flat', () => {
      const w = right - left;
      const glass = c.createLinearGradient(0, 0, w, depth);
      glass.addColorStop(0, '#1a3857');
      glass.addColorStop(0.27, '#375e87');
      glass.addColorStop(0.38, '#577da2');
      glass.addColorStop(0.55, '#2a5077');
      glass.addColorStop(0.9, '#233e61');
      glass.addColorStop(1, '#385978');
      c.fillStyle = glass;
      c.fillRect(0, 0, w, depth);
      for (let x = 0; x < w; x += 4) rect(x, 0, 0.35, depth, '#c8e3f258');
      for (let y = 0; y < depth; y += depth / 12) rect(0, y, w, 0.35, '#c8e3f258');
      for (let x = 0; x < w; x += 20) rect(x, 0, x % 40 === 0 ? 1.2 : 0.7, depth, '#98b6cf');
      for (let y = 0; y <= depth; y += depth / 3) rect(0, y, w, 1, '#a5bed0');
      c.strokeStyle = '#a9c6d8';
      c.lineWidth = 1.6;
      c.strokeRect(0, 0, w, depth);
    });
  }
  function hedge(x, y) {
    slab(x, y, 10.2, 9, 0, 7, '#78a146', '#305935', '#3d713b');
    for (let i = 0; i < 12; i++) {
      const [a, b] = project(x + random() * 9, y + random() * 8, 7 + random() * 2);
      oval(a, b, 1.7, 1.4, ['#649037', '#569439', '#91b646', '#83af51'][i % 4]);
    }
  }
  function palm(x, y, scale = 1) {
    const [u, v] = project(x, y);
    c.save();
    c.translate(u, v);
    c.scale(scale, scale);
    oval(4, 2, 13, 4, '#31452555');
    line(
      [
        [0, 0],
        [1, -16],
        [-1, -34],
      ],
      '#755439',
      3.4,
    );
    for (let i = 0; i < 10; i++) {
      const angle = (i * Math.PI) / 5;
      const a = Math.cos(angle) * 20,
        b = Math.sin(angle) * 10 - 31;
      c.beginPath();
      c.moveTo(0, -33);
      c.quadraticCurveTo(a * 0.8, b - 19, a, b);
      c.quadraticCurveTo(a * 0.75, b - 9, 0, -33);
      c.fillStyle = ['#204f36', '#35704b', '#699a3d', '#559347', '#76aa4f'][i % 5];
      c.fill();
    }
    c.restore();
  }
  // A blue wayfinding sign inspired by the sign at the steps in the second photo.
  function librarySign() {
    const [a, b] = project(left + 28, front + 16);
    rect(a - 1, b - 24, 2, 24, '#a6adb1');
    rect(a - 18, b - 31, 36, 13, '#193f74');
    rect(a - 18, b - 31, 36, 1, '#617ea4');
    c.save();
    c.fillStyle = '#fcfcff';
    c.font = 'bold 6.5px Arial';
    c.textAlign = 'center';
    c.fillText('Library', a + 4, b - 22.5);
    line(
      [
        [a - 15, b - 24.5],
        [a - 8, b - 24.5],
      ],
      '#e7f0f5',
      1.1,
    );
    line(
      [
        [a - 12.5, b - 27],
        [a - 15, b - 24.5],
        [a - 12.5, b - 22],
      ],
      '#e7f0f5',
      1.1,
    );
    c.restore();
  }
  function field() {
    // A dry, worn cricket outfield with a slightly greener perimeter.
    const turf = c.createRadialGradient(552, 445, 16, 552, 445, 257);
    turf.addColorStop(0, '#aa995e');
    turf.addColorStop(0.65, '#9e9c57');
    turf.addColorStop(1, '#749751');
    c.fillStyle = turf;
    c.fillRect(312, 299, 481, 295);
    c.save();
    c.beginPath();
    c.rect(312, 299, 481, 295);
    c.clip();
    for (let i = 0; i < 1700; i++) {
      const u = 312 + random() * 481,
        v = 299 + random() * 295;
      oval(u, v, 4 + random() * 17, 2 + random() * 10, i % 3 === 0 ? '#74954f12' : '#b6835815');
    }
    for (let i = 0; i < 2900; i++) {
      oval(
        312 + random() * 481,
        299 + random() * 295,
        0.4 + random() * 2,
        0.4 + random(),
        i % 2 ? '#99724429' : '#eddb922c',
      );
    }
    for (let i = 0; i < 6; i++) rect(312 + i * 80, 299, 39.8, 295, '#b5da7720');
    c.restore();
  }
  function paintGround() {
    const w = data.width,
      h = data.height;
    slab(0, 0, w, h, -28, 20, '#1a413c', '#102b32', '#15333a');
    slab(0, 0, w, h, -8, 8, '#73a866', '#447451', '#5a8352');
    plane(0, 0, 0, 'flat', () => {
      rect(4, 4, w - 8, h - 8, '#58975b');
      for (let i = 0; i < 4400; i++)
        oval(
          random() * w,
          random() * h,
          random() * 2 + 1,
          1.4,
          random() > 0.5 ? '#abc96b50' : '#28544032',
        );
      c.lineJoin = 'round';
      c.lineCap = 'round';
      const parking = [
        [312, 69, 255],
        [572, 69, 189],
      ];
      rect(292, 55, 514, 27, '#a4af9d');
      for (const [sx, sy, span] of parking)
        for (let i = 0; i < span; i += 24) {
          rect(sx + i, sy - 11, 1, 19, '#faf2cc');
          if (random() < 0.25) continue;
          const x = sx + i + 5,
            y = sy - 11;
          rect(x + 2, y + 1, 12, 19, '#445364');
          rect(x, y, 12, 19, ['#f3ebdd', '#b4d6dd', '#e9855a', '#355368'][(i / 24) % 4]);
          rect(x + 1, y + 4, 10, 3, '#345363');
          rect(x + 1, y + 13, 10, 3, '#345363');
        }
      // Flag walk, perimeter paths and the painted cricket square.
      rect(837, 253, 74, 358, '#d19d75');
      for (let j = 257; j < 611; j += 8)
        line(
          [
            [838, j],
            [910, j],
          ],
          '#ad775b75',
          0.85,
        );
      rect(310, 252, 480, 41, '#91a45c');
      rect(305, 292, 495, 309, '#e1d4ac');
      field();
      c.strokeStyle = '#fff4ceab';
      c.lineWidth = 1.7;
      c.beginPath();
      c.ellipse(552, 446, 206, 130, 0, 0, Math.PI * 2);
      c.stroke();
      rect(536, 394, 32, 104, '#d7c486');
      rect(540, 394, 24, 104, '#e6cf91');
      for (const j of [398, 406, 486, 494]) rect(534, j, 36, 1.5, '#fffdec');
      for (const j of [399, 492]) rect(547, j, 10, 1.7, '#b58d51');
      // Roads in this drawing use the same coordinates as the Python graph.
      data.lanes.forEach((a, i) =>
        paintRoad(
          a,
          [0, 3, 4, 5, 6, 8].includes(i) ? 23 : 15,
          [0, 3, 4, 5, 6, 8].includes(i) ? '#667b80' : '#cbaf8e',
          [0, 3, 4, 5, 6, 8].includes(i),
        ),
      );
      data.gates.forEach((g) => paintRoad([g.point, g.join], 22, '#667b80', true));
      data.buildings.forEach((b) => {
        rect(b.x - 8, b.y - 7, b.w + 16, b.d + 15, '#ded3b6');
        paintRoad([b.door, b.join], 13, '#e5c39f');
        rect(b.x + 3, b.y + 4, b.w + 12, b.d + 9, '#1c433835');
        rect(b.x + 2, b.y + 2, b.w + 6, b.d + 6, '#1d413b49');
      });
      for (const a of data.areas) {
        const [x, y] = a.point;
        paintRoad([a.point, a.join], 10, '#decba7');
        rect(x - 55, y - 38, 110, 76, '#397453');
        lawn(x - 51, y - 34, 102, 68);
        c.strokeStyle = '#e2ffd6';
        c.lineWidth = 2;
        c.beginPath();
        c.arc(x, y, 24, 0, Math.PI * 2);
        c.stroke();
        c.fillStyle = '#f3ffdf';
        c.font = 'bold 28px Arial';
        c.textAlign = 'center';
        c.fillText(a.id.slice(-1).toUpperCase(), x, y + 10);
      }
      groundForSolarWalk();
      // Zebra crossings.
      for (const x of [40, 282, 820, 1080])
        for (const y of [45, 235, 628, 754]) {
          for (let j = -7; j < 10; j += 4) rect(x + j, y + 16, 2.2, 6, '#f3eac9');
        }
    });
  }
  // A shallow arch in local facade coordinates.
  function arch(x, y, w, h, paint) {
    c.fillStyle = paint;
    c.beginPath();
    c.moveTo(x, y + h);
    c.lineTo(x, y + w / 2);
    c.arc(x + w / 2, y + w / 2, w / 2, Math.PI, 2 * Math.PI);
    c.lineTo(x + w, y + h);
    c.closePath();
    c.fill();
  }
  const cream = ['#ffe4b4', '#fae4bb', '#cfaa83'],
    peach = ['#f0b07e', '#f7c08b', '#c78464'];
  function facade(width, b, west, entrance) {
    const h = elevation(b),
      warm = b.style === 'brick';
    const base = warm ? peach : cream;
    const stone = west ? base[2] : base[1],
      edge = west ? '#aa7c5b' : '#d49a6e';
    const tall = b.style === 'arches' || b.style === 'main';
    rect(0, 0, width, h, stone);
    rect(0, 0, width, 5, '#77544250');
    rect(0, h - 5, width, 5, edge);
    rect(0, h - 4, width, 1, '#f4e2bd');
    for (let j = 1; j < b.levels; j++) rect(0, j * 22 + 4, width, 1, '#6946252b');
    const n = Math.floor(width / 15);
    for (let i = 0; i < n; i++) {
      const x = (width * (i + 0.5)) / n - 4;
      if (entrance && Math.abs(x + 4 - width / 2) < 20) continue;
      if (tall && (i % 4 !== 0 || west)) {
        arch(x - 2, 7, 12, h - 15, edge);
        arch(x - 1, 7, 10, h - 15, west ? '#efd0a0' : '#fff5d7');
        arch(x, 10, 8, h - 18, west ? '#124549' : '#145954');
        rect(x + 1, 15, 2, h - 25, '#68b3a49c');
        for (let j = 1; j < b.levels; j++) rect(x, 3 + j * 22, 8, 3, stone);
      } else {
        for (let k = 0; k < b.levels; k++) {
          const y = 8 + k * 22;
          arch(x - 1, y - 1, 10, 15, edge);
          arch(x, y, 8, 13, west ? '#113b41' : '#1a504c');
          rect(x + 1, y + 4, 2, 8, '#54958c');
          rect(x - 1, y + 13, 10, 1.3, '#f9edc8');
        }
      }
    }
    if (!entrance) return;
    const mid = width / 2;
    rect(mid - 19, 0, 38, h, west ? '#ebc393' : '#ffe9c4');
    rect(mid - 18, 0, 2, h, edge);
    rect(mid + 16, 0, 2, h, edge);
    if (h > 60) {
      rect(mid - 11, 9, 22, h - 48, '#36555a');
      rect(mid - 10, 10, 20, h - 50, '#236360');
      for (let j = 15; j < h - 40; j += 10) rect(mid - 10, j, 20, 1, '#9bb7a8');
      rect(mid - 1, 10, 1.3, h - 50, '#97b1a4');
    }
    arch(mid - 14, h - 34, 28, 34, edge);
    arch(mid - 12, h - 32, 24, 32, '#fff1cc');
    arch(mid - 10, h - 30, 20, 30, '#193940');
    rect(mid - 9, h - 20, 18, 1.4, '#dfba89');
    rect(mid - 1, h - 19, 1.3, 19, '#c9ae7a');
    if (h > 47) rect(mid - 14, h - 39, 28, 2, '#8e5c42');
  }
  function roof(b, h) {
    const { x, y, w, d } = b;
    slab(x - 2, y - 2, w + 4, d + 4, h, 3, '#fff2cd', '#926949', '#b07a50');
    plane(x, y, h + 3, 'flat', () => {
      rect(2, 2, w - 4, d - 4, '#b7997c');
      rect(5, 5, w - 10, d - 10, b.style === 'brick' ? '#b6aa92' : '#e0d2b9');
      if (b.style === 'mosque') return;
      for (let j = 11; j < d - 22; j += 22) {
        for (let i = 12; i < w - 25; i += 23) {
          if (j < 33 && i < 51) continue;
          rect(i + 2, j + 2, 20, 15, '#a09785');
          rect(i, j, 20, 15, '#405d68');
          rect(i + 1, j + 1, 18, 12, '#344d59');
          rect(i, j + 7, 20, 1, '#7e989e');
          rect(i + 10, j, 1, 15, '#7e989e');
        }
      }
    });
    if (b.style !== 'mosque') slab(x + 10, y + 11, 30, 16, h + 3, 8, '#f7e4c2', '#b89778', '#dabb8e');
  }
  function dome(x, y, z, r) {
    const [u, v] = project(x, y, z);
    oval(u, v, r + 1, r * 0.29, '#af7931');
    const light = c.createRadialGradient(u - r * 0.37, v - r * 0.64, 0, u, v, r * 1.12);
    light.addColorStop(0, '#fff8a4');
    light.addColorStop(0.45, '#fbd652');
    light.addColorStop(1, '#cf8121');
    c.beginPath();
    c.arc(u, v, r, Math.PI, 2 * Math.PI);
    c.ellipse(u, v, r, r * 0.22, 0, 0, Math.PI);
    c.fillStyle = light;
    c.fill();
    rect(u - 1, v - r - 8, 2, 11, '#e2af45');
    oval(u, v - r - 7, 2, 2, '#ffdf6d');
  }
  // A decorative, pale-domed entrance at the field. Its identity is unconfirmed.
  function courtyardPortal(b) {
    const { x, y, d } = b,
      mid = y + d / 2;
    const top = elevation(b) + 5;
    slab(x - 10, mid - 37, 38, 74, 0, top, '#f4ddba', '#d6bc9c', '#fff0d4');
    plane(x - 10, mid + 37, top, 'west', () => {
      arch(9, 13, 56, top - 13, '#513e39');
      arch(15, 19, 44, top - 19, '#433d3f');
      arch(20, 26, 34, top - 26, '#233b46');
      for (let i = 0; i < 11; i++) {
        c.beginPath();
        c.arc(37, 41, 28, Math.PI + (i * Math.PI) / 11, Math.PI + ((i + 1) * Math.PI) / 11);
        c.arc(37, 41, 22, Math.PI + ((i + 1) * Math.PI) / 11, Math.PI + (i * Math.PI) / 11, true);
        c.closePath();
        c.fillStyle = i % 2 ? '#ad7759' : '#f9e9c6';
        c.fill();
      }
      for (const j of [7, 60]) {
        rect(j, 41, 7, top - 41, '#ead3ae');
        rect(j + 5, 41, 2, top - 41, '#b4987c');
        rect(j - 1, 39, 9, 4, '#f4e0bc');
      }
      rect(20, top - 35, 34, 3, '#bc9866');
      for (const j of [23, 49]) rect(j, top - 32, 2, 32, '#bdd2cb');
    });
    slab(x - 11, mid - 38, 40, 76, top, 3, '#fff4dd', '#9c8064', '#d0b695');
    const [u, v] = project(x + 10, mid, top + 5);
    const shade = c.createRadialGradient(u - 7, v - 13, 1, u, v, 23);
    shade.addColorStop(0, '#fffcee');
    shade.addColorStop(0.75, '#dbdccf');
    shade.addColorStop(1, '#95a7ac');
    c.beginPath();
    c.arc(u, v, 21, Math.PI, Math.PI * 2);
    c.ellipse(u, v, 21, 6, 0, 0, Math.PI);
    c.fillStyle = shade;
    c.fill();
  }
  function building(b) {
    const { x, y, w, d } = b,
      h = elevation(b),
      mosque = b.style === 'mosque';
    // Lower the buildings for path inspection so streets behind them stay visible.
    if (plan) {
      const top = mosque ? '#ffe3a3' : b.style === 'brick' ? '#e6b486' : '#e6d1ad';
      slab(x, y, w, d, 0, 8, top, '#996857', '#bb895e');
      plane(x, y, 8, 'flat', () => {
        c.strokeStyle = '#fff2cf';
        c.lineWidth = 3;
        c.strokeRect(4, 4, w - 8, d - 8);
        c.strokeStyle = '#ab8666';
        c.lineWidth = 1;
        c.strokeRect(9, 9, w - 18, d - 18);
        if (mosque) oval(w / 2, d / 2, 32, 32, '#e6b850');
        if (b.style === 'main') rect(0, d / 2 - 15, 11, 30, '#584639');
        else rect(w / 2 - 15, d - 11, 30, 11, '#584639');
      });
      return;
    }
    plane(x, y + d, h, 'south', () => facade(w, b, false, b.style !== 'main'));
    plane(x, y + d, h, 'west', () => facade(d, b, true, b.style === 'main'));
    roof(b, h);
    if (b.style === 'main') courtyardPortal(b);
    if (mosque) {
      dome(x + w / 2, y + d / 2, h + 12, 32);
      for (const ox of [x + 9, x + w - 19]) {
        slab(ox, y + d - 16, 10, 10, 0, h + 19, '#ffeacf', '#cba479', '#f7db9e');
        slab(ox - 2, y + d - 18, 14, 14, h + 15, 4, '#e0bd75', '#b58a59', '#efcc8b');
        dome(ox + 5, y + d - 11, h + 22, 7);
      }
    }
    for (let i = 0; i < 3; i++) {
      if (b.style === 'main')
        slab(x - 22 + 4 * i, y + d / 2 - 16, 4, 32, 0, 1 + i * 2, '#f9e0b8', '#b78f64', '#ddc39b');
      else slab(x + w / 2 - 16, y + d + 8 - i * 4, 32, 4, 0, 1 + i * 2, '#f4e1ba', '#cca579', '#c6a985');
    }
  }
  function tree(x, y, r) {
    const [u, v] = project(x, y);
    oval(u + r * 0.6, v + 2, r * 1.3, r * 0.52, '#11362e49');
    rect(u - 2, v - r * 1.9, 4, r * 1.9, '#795a3b');
    const leaf = random() > 0.5 ? ['#286243', '#44864a', '#87bb55'] : ['#19604d', '#348760', '#60ad6b'];
    oval(u, v - 1.38 * r, r, 1.06 * r, leaf[0]);
    oval(u - 1, v - 1.6 * r, r * 0.94, r * 0.95, leaf[1]);
    oval(u - 3, v - 2 * r, r * 0.63, r * 0.58, leaf[2]);
    oval(u + r * 0.51, v - 1.56 * r, r * 0.42, r * 0.42, leaf[2]);
  }
  function flag(x, y, index) {
    const [a, b] = project(x, y);
    oval(a, b, 4, 2, '#e9dfc4');
    rect(a - 1, b - 43, 2, 43, '#e2e9e6');
    oval(a, b - 43, 2, 2, '#f6c767');
    c.fillStyle = ['#ee6950', '#3478cc', '#f5fbff', '#fbc756', '#2eaf79'][index % 5];
    c.beginPath();
    c.moveTo(a + 1, b - 41);
    c.lineTo(a + 18, b - 36);
    c.lineTo(a + 18, b - 25);
    c.lineTo(a + 1, b - 30);
    c.closePath();
    c.fill();
  }
  function gate(g) {
    const [x, y] = g.point;
    const horizontal = x === 0 || x === data.width;
    const w = horizontal ? 6 : 37,
      d = horizontal ? 37 : 6;
    for (const k of [-1, 1]) {
      const a = x + (horizontal ? 0 : k * 15),
        b = y + (horizontal ? k * 15 : 0);
      slab(a - 3, b - 3, 6, 6, 0, 23, '#ffe5b8', '#c3966d', '#f2d0a1');
    }
    slab(x - w / 2, y - d / 2, w, d, 22, 6, '#a3ffe1', '#158579', '#2bb49a');
  }
  paintGround();
  // Sort the individual structures by depth so the near ones cover the far ones.
  const features = [];
  const put = (x, y, fn) => features.push({ depth: 0.63 * y - 0.29 * x, fn });
  for (const b of data.buildings) put(b.x + b.w * 0.5, b.y + b.d * 0.5, () => building(b));
  for (const g of data.gates) put(...g.point, () => gate(g));
  if (!plan) {
    for (let x = left + 21; x < right; x += 40) {
      for (const y of [back + 5, front - 5]) {
        put(x, y, () => truss(x, y));
      }
    }
    // Draw the entire roof after the supporting frames and behind the field.
    if (roofOn) put(left - 4, front + 1, solarRoof);
    put(left, front + 20, librarySign);
    for (let x = left + 1; x < right - 8; x += 10) {
      if (Math.abs(x + 5 - opening) > 23) put(x, front + 10, () => hedge(x, front + 8));
    }
    for (const x of [319, 405, 495, 605, 695, 777]) {
      put(x, front + 23, () => palm(x, front + 23, 0.72));
    }
  }
  for (let i = 0; i < 10; i++) {
    const y = 282 + i * 33;
    if (Math.abs(y - 434) > 20) put(864, y, () => flag(867, y, i));
  }
  function grove(x, y, r) {
    put(x, y, () => tree(x, y, r));
  }
  for (let i = 0; i < 36; i++) {
    const x = 18 + 31 * i;
    if (Math.abs(x - 820) > 34) grove(x, 15, 9 + random() * 4);
    if (Math.abs(x - 282) > 34) grove(x, 786, 8 + random() * 3);
  }
  for (let y = 65; y < 753; y += 31) {
    if (Math.abs(y - 235) > 36) grove(12, y, 10 + random() * 5);
    if (Math.abs(y - 628) > 36) grove(1108, y, 11 + random() * 4);
  }
  for (let i = 0; i < 18; i++) grove(332 + i * 26, 606, 6 + random() * 2);
  for (let i = 0; i < 12; i++) {
    grove(302, 280 + i * 27, 7 + random() * 3);
    grove(799, 285 + i * 26, 6 + random() * 2);
  }
  for (const x of [82, 107, 198, 226]) grove(x, 446, 10);
  for (const x of [320, 551, 564, 769, 788]) grove(x, 195, 10);
  for (const x of [76, 125, 169, 211, 239]) grove(x, 265, 10);
  for (const y of [300, 341, 390, 482, 521, 568]) grove(897, y, 8);
  for (const f of features.sort((a, b) => a.depth - b.depth)) f.fn();
  return canvas;
}
