# Frontend Module

## Purpose

The frontend module provides the complete responsive user interface for Fashion-AI.

## Components

- `index.html`: styles, page layout, recommendation modules, API calls, and favorites behavior

## Use Cases

- Browse fashion recommendations
- Select occasions and styles
- Explore personality and celebrity looks
- View trending fashion
- Save and remove favorite outfits
- Send AI recommendation requests to the backend

## Input

- Occasion: college, party, wedding, interview, festival
- Style: casual, western, traditional, formal, trendy
- Personality: minimal, bold, creative, romantic, sporty
- Celebrity style: Korean, Bollywood, Hollywood, street, classic

## Output

- Fashion outfit cards
- Outfit name and description
- AI result status and 2026 trend context
- Saved favorites list
- Validation or fallback messages

## API Interaction

```javascript
POST /api/ai/recommend
{
  "occasion": "party",
  "style": "western"
}
```

## Run Locally

```bash
python -m http.server 8000 --directory frontend
```

Open `http://127.0.0.1:8000`.

## Test Cases

| ID | Input or Action | Expected Output |
|---|---|---|
| FE-01 | Open website | Fashion-AI page loads |
| FE-02 | Select College + Casual | College casual recommendations appear |
| FE-03 | Select Party + Western | Western party recommendations appear |
| FE-04 | Select minimal personality | Minimal-style cards appear |
| FE-05 | Select Bollywood celebrity style | Bollywood-inspired cards appear |
| FE-06 | Save an outfit | Favorite is stored and confirmation appears |
| FE-07 | Save the same outfit twice | Duplicate warning appears |
| FE-08 | Remove a favorite | Outfit disappears from Favorites |
| FE-09 | Reload page | Saved favorites remain |
| FE-10 | AI backend unavailable | Local catalog fallback is shown |

## Edge Cases

- Corrupted `fashionAI_favorites` local-storage JSON
- Empty favorites list
- Duplicate favorite selection
- Missing catalog item or invalid key
- API timeout or unavailable backend
- API returns an invalid JSON response
- Unsupported browser local storage
- Missing image resource
- Slow or offline image loading
- Small mobile, tablet, and desktop viewports

## Favorites Storage

Favorites use browser local storage under:

```text
fashionAI_favorites
```
