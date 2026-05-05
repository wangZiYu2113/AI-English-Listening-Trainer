// 扫描 transcripts/ 目录下所有 *.json，生成 playlist.js
// 用法: node scripts/generate-playlist.js

const fs = require('fs');
const path = require('path');

const root = path.resolve(__dirname, '..');
const transcriptsDir = path.join(root, 'transcripts');
const files = fs.readdirSync(transcriptsDir).filter(f => f.endsWith('.json'));

const items = files.map(f => {
  const data = JSON.parse(fs.readFileSync(path.join(transcriptsDir, f), 'utf-8'));
  const audioFile = data.file || f.replace('.json', '.mp3');
  const title = (audioFile)
    .replace(/\.(mp3|m4a|wav|ogg)$/i, '')
    .replace(/^cet4-\d+-/, '')
    .replace(/-/g, ' ')
    .replace(/\b\w/g, c => c.toUpperCase());
  return {
    title,
    audio: audioFile,
    sentences: data.sentences || []
  };
});

const output = 'const PLAYLIST = ' + JSON.stringify(items, null, 2) + ';\n';
fs.writeFileSync(path.join(root, 'playlist.js'), output);
console.log(`✓ playlist.js generated: ${items.length} entries`);
