# TradeQuest v6 신규 거래처 픽셀 엠블럼 9종 제작 프롬프트

아래 본문을 픽셀 아트 생성 AI에 그대로 입력합니다. 가능하면 기존 `assets/icons/buyer_*.png` 파일 2~3개 또는 `buyer_icons_montage.png`를 스타일 참고 이미지로 함께 첨부합니다.

## 생성 프롬프트

Cohesive pixel art UI icon set for a cheerful global trade tycoon PC game. Each cell is ONE different icon, in the exact numbered order. 32x32, transparent background, centered, front view, 1px dark navy outline (#1D4963), flat shading with one highlight, limited palette: #3DA9DC, #24B8A5, #1D4963, #FFC857, #FF8978, white. Readable at small size. No text unless a letter is specified.

Create exactly 9 distinct buyer emblems in a clean 3-by-3 sprite sheet. Every cell must be exactly 32x32 pixels, so the complete sprite sheet is 96x96 pixels. Use equal-sized cells in this exact order, left to right and top to bottom. No grid lines, no cell borders, no labels, no numbers, no margin, no padding, no background color. Every icon must be fully contained inside its own cell. Keep the pixel grid crisp with no anti-aliasing, blur, gradients, shadows outside the sprite, or photorealistic details.

The design must match the attached existing TradeQuest buyer icons: tiny readable storefronts, specialist shops or compact industrial buildings, viewed from the front, with simple roof/awning silhouettes, a few bright windows, a dark navy outline and transparent pixels around the subject. These are small UI emblems, not character portraits or full scenes. Make each of the nine icons visually distinct while keeping the same art direction, outline thickness, scale, perspective and visual weight.

1. `buyer_tokyo_life.png` — 도쿄 라이프 셀렉트: a neat lifestyle-goods shop with a simple modern storefront, a small tote bag and household item display; calm sky-blue and mint accents.
2. `buyer_chiba.png` — 치바 푸드 마켓: a friendly neighborhood food market with a compact grocery storefront and a tiny food basket / packaged-food display; warm sunshine-yellow and coral accents.
3. `buyer_kobe_daily.png` — 고베 데일리 쇼핑: a daily-goods and stationery shop, showing a tiny notebook and pen in the front window; mint and sky-blue accents.
4. `buyer_fukuoka_premium.png` — 후쿠오카 프리미엄 푸드: a premium food shop with a slightly more polished awning and a small seaweed / gourmet food display; deep ocean-navy and sunshine-yellow accents.
5. `buyer_saitama.png` — 사이타마 뷰티 파트너스: a compact cosmetics boutique with two tiny bottle silhouettes in the window; coral, white and mint accents.
6. `buyer_shizuoka.png` — 시즈오카 테크 서플라이: a small electronics-parts supplier building with one clearly readable microchip motif; sky-blue and ocean-navy accents.
7. `buyer_tokyo_grand.png` — 도쿄 그랜드 리테일: a larger department-store facade with two simple levels and a tiny shopping-bag display; elegant but still readable at 32x32.
8. `buyer_osaka_premium.png` — 오사카 프리미엄 브랜드 그룹: a premium beauty boutique with one prominent cosmetics bottle and a refined awning; white, coral and restrained sunshine-yellow accents.
9. `buyer_nagoya_advanced.png` — 나고야 어드밴스드 인더스트리: an advanced industrial supplier / precision-parts factory with a small gear-and-chip motif; sky-blue, mint and dark navy accents.

Keep all storefront details large and simple enough to remain recognizable at native 32x32 resolution. Do not write company names, Japanese characters, English letters, numbers, flags, logos, watermarks or decorative text. Do not add people. The result should look like nine sibling icons from the same existing game asset pack.

## 출력 지시

- 가능하면 3×3 원본 스프라이트 시트와 각 칸을 개별 PNG로 함께 출력합니다.
- 개별 저장이 안 되면 왼쪽 위부터 오른쪽 아래 순서대로 정확히 32×32씩 잘라 9개 PNG로 분리합니다.
- 투명 배경 RGBA PNG로 저장합니다. 크기는 각 파일 32×32 픽셀입니다.
- 파일명은 위 목록의 파일명을 그대로 사용합니다.
- 파일 9개를 프로젝트의 `TradeQuest_v6/assets/icons/` 폴더에 넣습니다. 현재 코드에는 임시 공통 아이콘 fallback이 있으므로, 파일을 넣는 즉시 개별 아이콘으로 표시됩니다.
