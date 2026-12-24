import { build } from 'esbuild';
import { mkdir,readFile,writeFile } from 'node:fs/promises';
const out = new URL('../../docs/planning/assets/coach-audition/', import.meta.url);
await mkdir(out,{recursive:true});
const built=await build({entryPoints:[new URL('./scene.js',import.meta.url).pathname.replace(/^\/(\w:)/,'$1')],bundle:true,write:false,minify:true,target:'es2018',format:'iife',legalComments:'eof'});
const template=await readFile(new URL('./template.html',import.meta.url),'utf8');
await writeFile(new URL('index.html',out),template.replace('/* COACH_SCENE */',built.outputFiles[0].text));
console.log('Built standalone offline coach audition');
