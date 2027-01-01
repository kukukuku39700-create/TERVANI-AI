#!/usr/bin/env python3
"""
Tervani AI repository bootstrapper.
Run: python setup-tervani.py
Creates the complete starter project structure in the current directory.
Existing files are preserved unless --force is supplied.
"""
from pathlib import Path
import argparse
import json
import struct
import zlib

FILES = {
"package.json": r'''{
  "name": "tervani-ai",
  "private": true,
  "version": "0.1.0",
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "tsc && vite build",
    "tauri": "tauri"
  },
  "dependencies": {
    "@tauri-apps/api": "^2.0.0",
    "react": "^18.3.1",
    "react-dom": "^18.3.1"
  },
  "devDependencies": {
    "@tauri-apps/cli": "^2.0.0",
    "@types/react": "^18.3.1",
    "@types/react-dom": "^18.3.1",
    "@vitejs/plugin-react": "^4.3.0",
    "typescript": "^5.6.0",
    "vite": "^5.4.0"
  }
}''',
"vite.config.ts": r'''import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  clearScreen: false,
  server: { port: 1420, strictPort: true }
});''',
"tsconfig.json": r'''{
  "compilerOptions": {
    "target": "ES2020",
    "useDefineForClassFields": true,
    "lib": ["ES2020", "DOM", "DOM.Iterable"],
    "module": "ESNext",
    "skipLibCheck": true,
    "moduleResolution": "bundler",
    "allowImportingTsExtensions": true,
    "resolveJsonModule": true,
    "isolatedModules": true,
    "noEmit": true,
    "jsx": "react-jsx",
    "strict": true,
    "noUnusedLocals": true,
    "noUnusedParameters": true,
    "noFallthroughCasesInSwitch": true
  },
  "include": ["src"]
}''',
".gitignore": r'''node_modules/
dist/
src-tauri/target/
src-tauri/gen/
*.gguf
*.bin
*.safetensors
*.onnx
*.ct2
*.sqlite
*.sqlite-journal
*.sqlite-wal
*.log
.env
.env.*
*.keystore
*.jks
*.p12
''',
"index.html": r'''<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>Tervani AI</title>
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="/src/main.tsx"></script>
  </body>
</html>''',
"src/main.tsx": r'''import React from "react";
import ReactDOM from "react-dom/client";
import catalogue from "../models/catalogue/chat-models.json";
import { ModelManagerAndTranslator } from "./components/ModelManagerAndTranslator";
import { ModelManifestEntry } from "./types/tervani";

const isAndroid = /Android/i.test(navigator.userAgent);

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <ModelManagerAndTranslator
      models={catalogue as ModelManifestEntry[]}
      installedIds={[]}
      availableRamGb={isAndroid ? 4.0 : 8.0}
      isAndroid={isAndroid}
      onRequestDownload={(m) =>
        alert(`Confirm download: ${m.file_name} (~${m.file_size_gb} GB) from ${m.source_repository}`)
      }
      onImportLocalGguf={() =>
        alert("Local GGUF import connects to the native file picker without executing model files.")
      }
      onRemoveModel={() => {}}
    />
  </React.StrictMode>
);''',
"src/types/tervani.ts": r'''export type PlatformTarget = "android" | "windows" | "macos" | "linux";
export type ResourceClass = "small" | "medium" | "large";
export type FitRating = "Good fit" | "May be slow" | "Not recommended";

export interface ModelManifestEntry {
  model_id: string;
  display_name: string;
  publisher: string;
  source_repository: string;
  revision: string;
  file_name: string;
  format: "GGUF";
  quantization: string;
  estimated_ram_gb_min: number;
  estimated_ram_gb_max: number;
  file_size_gb: number;
  resource_class: ResourceClass;
  community_modified: boolean;
  featured_small: boolean;
  license_id: string;
  license_url: string;
  model_card_url: string;
  capabilities: string[];
  hardware_guidance: string;
}

export interface LanguageEntry {
  bcp47: string;
  iso639_1: string;
  englishName: string;
  nativeName: string;
  flagOrSymbol: string;
  direction: "ltr" | "rtl";
  packAvailable: boolean;
  packInstalled: boolean;
}

export function evaluateDeviceFit(
  model: ModelManifestEntry,
  availableRamGb: number,
  isAndroid: boolean
): { rating: FitRating; warning?: string } {
  const androidSafetyReserveGb = isAndroid ? 1.8 : 1.0;
  const safeBudgetGb = Math.max(0, availableRamGb - androidSafetyReserveGb);

  if (model.estimated_ram_gb_min > safeBudgetGb) {
    return {
      rating: "Not recommended",
      warning: `May exceed safe memory on this device (needs ~${model.estimated_ram_gb_min}–${model.estimated_ram_gb_max} GB RAM).`
    };
  }
  if (model.estimated_ram_gb_max > safeBudgetGb) {
    return {
      rating: "May be slow",
      warning: "Close to available memory headroom; keep prompts and context short."
    };
  }
  return { rating: "Good fit" };
}''',
"src/components/ModelManagerAndTranslator.tsx": r'''import React, { useMemo, useState } from "react";
import { evaluateDeviceFit, LanguageEntry, ModelManifestEntry } from "../types/tervani";

interface Props {
  models: ModelManifestEntry[];
  installedIds: string[];
  availableRamGb: number;
  isAndroid: boolean;
  onRequestDownload: (model: ModelManifestEntry) => void;
  onImportLocalGguf: () => void;
  onRemoveModel: (modelId: string) => void;
}

const LANGUAGES: LanguageEntry[] = [
  { bcp47: "hr", iso639_1: "hr", englishName: "Croatian", nativeName: "Hrvatski", flagOrSymbol: "🇭🇷", direction: "ltr", packAvailable: true, packInstalled: false },
  { bcp47: "en", iso639_1: "en", englishName: "English", nativeName: "English", flagOrSymbol: "🌐", direction: "ltr", packAvailable: true, packInstalled: false },
  { bcp47: "de", iso639_1: "de", englishName: "German", nativeName: "Deutsch", flagOrSymbol: "🇩🇪", direction: "ltr", packAvailable: true, packInstalled: false }
];

export const ModelManagerAndTranslator: React.FC<Props> = ({
  models, installedIds, availableRamGb, isAndroid,
  onRequestDownload, onImportLocalGguf, onRemoveModel
}) => {
  const [tab, setTab] = useState<"models" | "translate">("models");
  const [classFilter, setClassFilter] = useState<"all" | "small" | "medium" | "large">("all");
  const [onlySmallFeatured, setOnlySmallFeatured] = useState<boolean>(isAndroid);
  const [langQuery, setLangQuery] = useState<string>("");
  const [sourceLang, setSourceLang] = useState<string>("en");
  const [targetLang, setTargetLang] = useState<string>("hr");
  const [sourceText, setSourceText] = useState<string>("");

  const filteredModels = useMemo(() => models.filter((m) =>
    (classFilter === "all" || m.resource_class === classFilter) &&
    (!onlySmallFeatured || m.featured_small)
  ), [models, classFilter, onlySmallFeatured]);

  const filteredLanguages = useMemo(() => {
    const q = langQuery.trim().toLowerCase();
    if (!q) return LANGUAGES;
    return LANGUAGES.filter((l) =>
      [l.englishName, l.nativeName, l.bcp47, l.iso639_1].some(v => v.toLowerCase().includes(q))
    );
  }, [langQuery]);

  return (
    <div style={{ backgroundColor: "#FFFFFF", color: "#0D2454", minHeight: "100vh", fontFamily: "system-ui, -apple-system, sans-serif" }}>
      <header style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "12px 16px", borderBottom: "1px solid #D8E2F2" }}>
        <strong>🔵 TERVANI AI</strong>
        <div style={{ display: "flex", gap: 8 }}>
          <button type="button" onClick={() => setTab("models")}>Models</button>
          <button type="button" onClick={() => setTab("translate")}>Translate</button>
        </div>
      </header>

      {tab === "models" ? (
        <main style={{ padding: 16 }}>
          <p style={{ fontSize: 13 }}>Detected RAM: <strong>{availableRamGb.toFixed(1)} GB</strong> · Local-only GGUF runtime</p>
          <div style={{ display: "flex", flexWrap: "wrap", gap: 8, marginBottom: 12 }}>
            <button type="button" onClick={() => setClassFilter("all")}>All</button>
            <button type="button" onClick={() => setClassFilter("small")}>Small (Android)</button>
            <button type="button" onClick={() => setClassFilter("medium")}>Medium</button>
            <button type="button" onClick={() => setClassFilter("large")}>Large</button>
            <button type="button" onClick={() => setOnlySmallFeatured(v => !v)}>{onlySmallFeatured ? "Showing Quick Small Picks" : "Show Quick Small Picks"}</button>
            <button type="button" onClick={onImportLocalGguf}>Import .gguf</button>
          </div>
          <div style={{ display: "grid", gap: 12 }}>
            {filteredModels.map(model => {
              const fit = evaluateDeviceFit(model, availableRamGb, isAndroid);
              const isInstalled = installedIds.includes(model.model_id);
              return (
                <article key={model.model_id} style={{ border: "1px solid #D8E2F2", borderRadius: 10, padding: 12 }}>
                  <div style={{ display: "flex", justifyContent: "space-between", gap: 8 }}>
                    <strong>{model.display_name}</strong>
                    <span style={{ color: "#0E76F0", fontWeight: 600 }}>{fit.rating}</span>
                  </div>
                  <p style={{ margin: "6px 0", fontSize: 13 }}>Size: ~{model.file_size_gb} GB · Est. RAM: {model.estimated_ram_gb_min}–{model.estimated_ram_gb_max} GB · Quant: {model.quantization}</p>
                  <p style={{ margin: "6px 0", fontSize: 13 }}>{model.hardware_guidance}</p>
                  {model.community_modified && <p style={{ margin: "4px 0", fontSize: 12 }}>Label: Community-modified model</p>}
                  {fit.warning && <p role="alert" style={{ margin: "6px 0", fontSize: 12, color: "#9A3412" }}>Warning: {fit.warning}</p>}
                  <p style={{ margin: "6px 0", fontSize: 12 }}>
                    Creator: {model.publisher} · Licence: <a href={model.license_url} target="_blank" rel="noreferrer">{model.license_id}</a> · <a href={model.model_card_url} target="_blank" rel="noreferrer">Source / Model Card</a>
                  </p>
                  <div style={{ display: "flex", gap: 8, marginTop: 8 }}>
                    <button type="button" onClick={() => onRequestDownload(model)}>{isInstalled ? "Update / Re-download" : "Download"}</button>
                    {isInstalled && <button type="button" onClick={() => onRemoveModel(model.model_id)}>Remove</button>}
                  </div>
                </article>
              );
            })}
          </div>
        </main>
      ) : (
        <main style={{ padding: 16 }}>
          <h2>Offline Translator</h2>
          <label style={{ display: "block", marginBottom: 8 }}>
            Search languages (name, native name, or code):
            <input type="search" value={langQuery} onChange={e => setLangQuery(e.target.value)} placeholder="e.g. Croatian, Hrvatski, hr" style={{ display: "block", width: "100%", marginTop: 4, padding: 8 }} />
          </label>
          <div style={{ display: "flex", gap: 12, marginBottom: 12 }}>
            <label style={{ flex: 1 }}>From:
              <select value={sourceLang} onChange={e => setSourceLang(e.target.value)} style={{ display: "block", width: "100%", padding: 6 }}>
                {filteredLanguages.map(lang => <option key={lang.bcp47} value={lang.bcp47}>{lang.englishName} {lang.flagOrSymbol} ({lang.nativeName})</option>)}
              </select>
            </label>
            <label style={{ flex: 1 }}>To:
              <select value={targetLang} onChange={e => setTargetLang(e.target.value)} style={{ display: "block", width: "100%", padding: 6 }}>
                {filteredLanguages.map(lang => <option key={lang.bcp47} value={lang.bcp47}>{lang.englishName} {lang.flagOrSymbol} ({lang.nativeName})</option>)}
              </select>
            </label>
          </div>
          <textarea rows={4} value={sourceText} onChange={e => setSourceText(e.target.value)} placeholder="Enter text to translate locally..." style={{ width: "100%", padding: 8 }} />
          <p style={{ fontSize: 12 }}>Selected pair: {sourceLang} → {targetLang} · Runs locally once the language pack is installed.</p>
          <p style={{ fontSize: 12 }}>Translation execution is a placeholder until an offline translation engine and language packs are integrated.</p>
        </main>
      )}
    </div>
  );
};''',
"src-tauri/Cargo.toml": r'''[package]
name = "tervani_ai"
version = "0.1.0"
description = "Tervani AI local assistant and offline translator"
authors = ["Tervani AI"]
edition = "2021"

[lib]
name = "tervani_ai_lib"
crate-type = ["lib", "cdylib", "staticlib"]

[build-dependencies]
tauri-build = { version = "2.0.0", features = [] }

[dependencies]
tauri = { version = "2.0.0", features = [] }
serde = { version = "1.0", features = ["derive"] }
serde_json = "1.0"''',
"src-tauri/tauri.conf.json": r'''{
  "$schema": "https://schema.tauri.app/config/2",
  "productName": "Tervani AI",
  "version": "0.1.0",
  "identifier": "org.tervani.ai",
  "build": {
    "beforeDevCommand": "npm run dev",
    "devUrl": "http://localhost:1420",
    "beforeBuildCommand": "npm run build",
    "frontendDist": "../dist"
  },
  "app": {
    "windows": [{ "title": "Tervani AI", "width": 1024, "height": 720 }],
    "security": { "csp": null }
  },
  "bundle": {
    "active": true,
    "targets": "all",
    "icon": [
      "icons/32x32.png",
      "icons/128x128.png",
      "icons/128x128@2x.png",
      "icons/icon.icns",
      "icons/icon.ico"
    ]
  }
}''',
"src-tauri/build.rs": r'''fn main() {
    tauri_build::build()
}''',
"src-tauri/src/main.rs": r'''#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

fn main() {
    tervani_ai_lib::run()
}''',
"src-tauri/src/lib.rs": r'''#[tauri::command]
fn app_info() -> &'static str {
    "Tervani AI local-first shell"
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .invoke_handler(tauri::generate_handler![app_info])
        .run(tauri::generate_context!())
        .expect("error while running Tervani AI");
}''',
".github/workflows/build-all-platforms.yml": r'''name: Build Tervani AI

on:
  push:
    branches: ["main"]
  workflow_dispatch:

jobs:
  build-android-apk:
    runs-on: ubuntu-24.04
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: 22
      - uses: dtolnay/rust-toolchain@stable
        with:
          targets: aarch64-linux-android
      - uses: actions/setup-java@v4
        with:
          distribution: temurin
          java-version: 17
      - uses: android-actions/setup-android@v3
      - name: Install frontend dependencies
        run: npm install
      - name: Generate Tauri icon assets
        run: |
          python3 -m pip install --user Pillow
          python3 - <<'PY'
          from PIL import Image, ImageDraw
          from pathlib import Path
          p = Path("src-tauri/icons")
          p.mkdir(parents=True, exist_ok=True)
          for size, name in [(32,"32x32.png"),(128,"128x128.png"),(256,"128x128@2x.png")]:
              im = Image.new("RGBA", (size,size), "#0E76F0")
              d = ImageDraw.Draw(im)
              margin = size // 5
              d.rounded_rectangle((margin,margin,size-margin,size-margin), radius=size//6, fill="white")
              d.text((size//2,size//2), "T", fill="#0D2454", anchor="mm")
              im.save(p/name)
          Image.open(p/"128x128.png").save(p/"icon.ico", format="ICO")
          PY
      - name: Initialize Android project if missing
        run: |
          if [ ! -d "src-tauri/gen/android" ]; then
            npx tauri android init
          fi
      - name: Build Android APK (debug)
        run: npx tauri android build --apk --debug
      - name: Upload APK artifact
        uses: actions/upload-artifact@v4
        with:
          name: tervani-ai-android-apk
          path: src-tauri/gen/android/app/build/outputs/apk/**/debug/*.apk
''',
}

MODELS = [
  {
    "model_id":"qwen3-0.6b-q4_k_m","display_name":"Qwen3 0.6B","publisher":"Qwen / Community GGUF",
    "source_repository":"https://huggingface.co/Qwen/Qwen3-0.6B-GGUF","revision":"main",
    "file_name":"Qwen3-0.6B-Q4_K_M.gguf","format":"GGUF","quantization":"Q4_K_M",
    "estimated_ram_gb_min":1.0,"estimated_ram_gb_max":2.0,"file_size_gb":0.5,
    "resource_class":"small","community_modified":False,"featured_small":True,
    "license_id":"Apache-2.0","license_url":"https://www.apache.org/licenses/LICENSE-2.0",
    "model_card_url":"https://huggingface.co/Qwen/Qwen3-0.6B-GGUF","capabilities":["text-chat"],
    "hardware_guidance":"Best starter option for phones and low-memory devices."
  },
  {
    "model_id":"dolphin-3.0-qwen2.5-1.5b-q4_k_m","display_name":"Dolphin 3.0 Qwen2.5 1.5B","publisher":"Eric Hartford / GGUF Quantizers",
    "source_repository":"https://huggingface.co","revision":"main","file_name":"Dolphin3.0-Qwen2.5-1.5B-Q4_K_M.gguf",
    "format":"GGUF","quantization":"Q4_K_M","estimated_ram_gb_min":2.0,"estimated_ram_gb_max":3.0,
    "file_size_gb":1.0,"resource_class":"small","community_modified":True,"featured_small":True,
    "license_id":"Check-Model-Card","license_url":"https://huggingface.co","model_card_url":"https://huggingface.co",
    "capabilities":["text-chat"],"hardware_guidance":"Small low-refusal option; monitor available RAM on 4 GB phones."
  },
  {
    "model_id":"dolphin-3.0-qwen2.5-3b-q4_k_m","display_name":"Dolphin 3.0 Qwen2.5 3B","publisher":"Eric Hartford / GGUF Quantizers",
    "source_repository":"https://huggingface.co","revision":"main","file_name":"Dolphin3.0-Qwen2.5-3B-Q4_K_M.gguf",
    "format":"GGUF","quantization":"Q4_K_M","estimated_ram_gb_min":4.0,"estimated_ram_gb_max":5.0,
    "file_size_gb":2.1,"resource_class":"small","community_modified":True,"featured_small":True,
    "license_id":"Check-Model-Card","license_url":"https://huggingface.co","model_card_url":"https://huggingface.co",
    "capabilities":["text-chat"],"hardware_guidance":"Small everyday model; may trigger memory pressure on smaller phones."
  },
  {
    "model_id":"qwen3-4b-heretic-q4_k_m","display_name":"Qwen3 4B Heretic","publisher":"Community Variant",
    "source_repository":"https://huggingface.co","revision":"main","file_name":"Qwen3-4B-Heretic-Q4_K_M.gguf",
    "format":"GGUF","quantization":"Q4_K_M","estimated_ram_gb_min":5.0,"estimated_ram_gb_max":6.0,
    "file_size_gb":2.5,"resource_class":"small","community_modified":True,"featured_small":True,
    "license_id":"Check-Model-Card","license_url":"https://huggingface.co","model_card_url":"https://huggingface.co",
    "capabilities":["text-chat"],"hardware_guidance":"Community-modified 4B model; requires generous free RAM."
  },
  {
    "model_id":"dolphin-3.0-8b-q4_k_m","display_name":"Dolphin 3.0 8B","publisher":"Eric Hartford / GGUF Quantizers",
    "source_repository":"https://huggingface.co","revision":"main","file_name":"Dolphin-3.0-8B-Q4_K_M.gguf",
    "format":"GGUF","quantization":"Q4_K_M","estimated_ram_gb_min":8.0,"estimated_ram_gb_max":10.0,
    "file_size_gb":4.8,"resource_class":"medium","community_modified":True,"featured_small":False,
    "license_id":"Check-Model-Card","license_url":"https://huggingface.co","model_card_url":"https://huggingface.co",
    "capabilities":["text-chat"],"hardware_guidance":"Medium everyday model; intended for desktops or high-memory devices."
  },
  {
    "model_id":"gemma-4-e4b-heretic-q4","display_name":"Gemma 4 E4B Heretic","publisher":"Community Variant (Gemma base)",
    "source_repository":"https://huggingface.co","revision":"main","file_name":"Gemma-4-E4B-Heretic-Q4.gguf",
    "format":"GGUF","quantization":"Q4","estimated_ram_gb_min":8.0,"estimated_ram_gb_max":10.0,
    "file_size_gb":5.2,"resource_class":"medium","community_modified":True,"featured_small":True,
    "license_id":"Gemma-Terms-Verify","license_url":"https://ai.google.dev/gemma/terms","model_card_url":"https://huggingface.co",
    "capabilities":["text-chat"],"hardware_guidance":"Check Gemma licence terms before distribution; high memory requirement."
  },
  {
    "model_id":"llama-3.1-8b-abliterated-q4","display_name":"Llama 3.1 8B Abliterated","publisher":"Community Variant (Llama 3.1 base)",
    "source_repository":"https://huggingface.co","revision":"main","file_name":"Meta-Llama-3.1-8B-Abliterated-Q4.gguf",
    "format":"GGUF","quantization":"Q4","estimated_ram_gb_min":8.0,"estimated_ram_gb_max":10.0,
    "file_size_gb":5.5,"resource_class":"medium","community_modified":True,"featured_small":False,
    "license_id":"Check-Llama-License","license_url":"https://huggingface.co","model_card_url":"https://huggingface.co",
    "capabilities":["text-chat"],"hardware_guidance":"Alternative 8B model for higher-memory machines."
  },
  {
    "model_id":"qwen3-4b-heretic-hi-quant","display_name":"Qwen3 4B Heretic (Higher-Quality Quantization)","publisher":"Community Variant",
    "source_repository":"https://huggingface.co","revision":"main","file_name":"Qwen3-4B-Heretic-Q6_K.gguf",
    "format":"GGUF","quantization":"Q6_K","estimated_ram_gb_min":6.0,"estimated_ram_gb_max":8.0,
    "file_size_gb":3.8,"resource_class":"medium","community_modified":True,"featured_small":False,
    "license_id":"Check-Model-Card","license_url":"https://huggingface.co","model_card_url":"https://huggingface.co",
    "capabilities":["text-chat"],"hardware_guidance":"Higher-precision quantization increases storage and RAM use."
  },
  {
    "model_id":"lfm2.5-24b-a2b-uncensored","display_name":"LFM2.5 24B-A2B Uncensored","publisher":"Community Variant",
    "source_repository":"https://huggingface.co","revision":"main","file_name":"LFM2.5-24B-A2B-Uncensored-Q4.gguf",
    "format":"GGUF","quantization":"Q4","estimated_ram_gb_min":20.0,"estimated_ram_gb_max":24.0,
    "file_size_gb":15.4,"resource_class":"large","community_modified":True,"featured_small":False,
    "license_id":"Check-Model-Card","license_url":"https://huggingface.co","model_card_url":"https://huggingface.co",
    "capabilities":["text-chat"],"hardware_guidance":"Large model for desktop/workstation hardware only."
  },
  {
    "model_id":"qwen3.8-27b-uncensored","display_name":"Qwen3.8 27B Uncensored","publisher":"Community Variant",
    "source_repository":"https://huggingface.co","revision":"main","file_name":"Qwen3.8-27B-Uncensored-Q4.gguf",
    "format":"GGUF","quantization":"Q4","estimated_ram_gb_min":24.0,"estimated_ram_gb_max":32.0,
    "file_size_gb":17.0,"resource_class":"large","community_modified":True,"featured_small":False,
    "license_id":"Check-Model-Card","license_url":"https://huggingface.co","model_card_url":"https://huggingface.co",
    "capabilities":["text-chat"],"hardware_guidance":"Requires high-memory desktop/workstation hardware."
  },
  {
    "model_id":"gemma-4-26b-a4b","display_name":"Gemma 4 26B A4B","publisher":"Google / Community GGUF",
    "source_repository":"https://huggingface.co","revision":"main","file_name":"Gemma-4-26B-A4B-Q4.gguf",
    "format":"GGUF","quantization":"Q4","estimated_ram_gb_min":20.0,"estimated_ram_gb_max":24.0,
    "file_size_gb":15.0,"resource_class":"large","community_modified":False,"featured_small":False,
    "license_id":"Gemma-Terms-Verify","license_url":"https://ai.google.dev/gemma/terms","model_card_url":"https://huggingface.co",
    "capabilities":["text-chat"],"hardware_guidance":"Large model; verify Gemma licence terms and system RAM."
  }
]

def main():
    parser = argparse.ArgumentParser(description="Generate the Tervani AI starter repository.")
    parser.add_argument("--force", action="store_true", help="Overwrite files that already exist.")
    args = parser.parse_args()

    for name, content in FILES.items():
        path = Path(name)
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists() and not args.force:
            print(f"SKIP existing: {name}")
            continue
        path.write_text(content, encoding="utf-8")
        print(f"CREATED: {name}")

    catalogue = Path("models/catalogue/chat-models.json")
    catalogue.parent.mkdir(parents=True, exist_ok=True)
    if catalogue.exists() and not args.force:
        print(f"SKIP existing: {catalogue}")
    else:
        catalogue.write_text(json.dumps(MODELS, indent=2) + "\n", encoding="utf-8")
        print(f"CREATED: {catalogue}")

    print("\nTervani AI starter files generated.")
    print("Next: npm install")
    print("Then: npx tauri android init (first Android setup)")
    print("Note: the workflow currently builds an Android debug APK; desktop jobs can be added later.")

if __name__ == "__main__":
    main()
