// Extract the original alpha cutouts for V3. The gaps in the sheet vary by column.
const fs = require('node:fs')
const path = require('node:path')
const sharp = require('sharp')
const v3 = path.resolve(__dirname, '../../../Interface/Inventory/V3')
const lines = fs.readFileSync(path.join(v3, 'heists.txt'), 'utf8').trim().split(/\r?\n/)
const xs = [0, 318, 638, 967, 1285, 1619]
const lastRow = [641, 658, 652, 671, 658]
async function slice() {
  const sheet = sharp(path.join(__dirname, 'Groceries.png'))
  for (let i=0; i<15; ++i) {
    const col = i%5, row = Math.floor(i/5)
    const name = lines.find(s => s.startsWith(String(154+i)+' ')).slice(4)
    const ys = [0, 328, lastRow[col], 971]
    const input = await sheet.clone().extract({
      left: xs[col], top: ys[row], width: xs[col+1]-xs[col], height: ys[row+1]-ys[row]
    }).png().toBuffer()
    await sharp(input).trim({threshold:8}).png().toFile(path.join(v3, 'Originals', name+'.png'))
  }
}
slice().catch(e=>{ console.error(e); process.exitCode=1 })
