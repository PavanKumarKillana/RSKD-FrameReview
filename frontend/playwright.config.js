import {defineConfig} from '@playwright/test';
export default defineConfig({
  testDir:'./e2e', timeout:60000, use:{
    baseURL:process.env.REVIEW_WEB_URL || 'http://localhost:8080',
    ...(process.env.USE_CHROME ? {channel:'chrome'} : {})
  }, workers:1
});

