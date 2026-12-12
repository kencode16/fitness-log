// 只把官方 SDK 打包成瀏覽器能直接載入的單一檔案（vendor/anthropic-sdk.mjs），網頁不連外部 CDN。
export { default } from "@anthropic-ai/sdk";
export * from "@anthropic-ai/sdk";
