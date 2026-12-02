/* 自訂題目（用 editor.html 產生，貼回這個檔案後 commit）
   brands:    新增的品牌，欄位跟 data/brands.js 一樣
   questions: 自己挑過的圖片題，會優先出現
     b      品牌 id
     u      圖片網址（放在 img/ 資料夾就寫 'img/xxx.jpg'，或完整 https 網址）
     k      'photo'（店面照片）或 'logo'（透明背景 logo）
     t      指定題型 'zoom' | 'tiles' | 'pixel' | 'sil'（不填就隨機）
     fx,fy  特寫拉遠的焦點（0～1，從左上角算）
     a      圖片作者　l 授權　d 來源網址
*/
export const CUSTOM = {
  brands: [],
  questions: []
};
