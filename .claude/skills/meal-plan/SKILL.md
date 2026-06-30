---
name: meal-plan
description: Plan a week (or any number) of meals from a few quick questions, then build an Instacart cart that's ready to order. Use when the user wants meal planning, recipe ideas mapped to groceries, a shopping list, or "fill my cart" / "order groceries" style requests. Asks about servings, days, diet, cuisine, budget, and pantry staples, then turns the plan into Instacart cart items.
---

# Meal Plan → Instacart

Turn a short intake into a concrete meal plan and a ready-to-checkout Instacart cart.
The user answers a few questions, you design the meals, then you load every ingredient
into their Instacart cart and hand them a checkout link. They never have to type a
grocery list.

## Tools you need

- **`AskUserQuestion`** — run the intake (multiple-choice, fast to answer).
- **`mcp__Instacart__cart`** — add ingredients to the cart and get the checkout URL.
- **`mcp__Instacart__search_products`** — only when you need to show options or a
  by-weight item (meat, deli, bulk produce) before adding.

If the Instacart tools aren't loaded yet, find them with `ToolSearch` (query:
`select:mcp__Instacart__cart,mcp__Instacart__search_products`).

## Step 1 — Intake (ask, don't assume)

Use **one** `AskUserQuestion` call with these questions (batch them — don't drip one at
a time). Skip any question the user already answered in their message.

1. **People & days** — "How many people, and how many days/dinners should I plan?"
   Offer options like *2 people · 3 dinners*, *2 people · 5 dinners*, *4 people · 5
   dinners*, *Just me · 4 dinners*. (multiSelect: false)
2. **Diet / restrictions** — "Any dietary style or restrictions?" Options:
   *No restrictions*, *Vegetarian*, *Vegan*, *High-protein*, *Gluten-free*,
   *Low-carb / keto*, *Dairy-free*. (multiSelect: true)
3. **Cuisine vibe** — "What flavors are you in the mood for?" Options:
   *Mediterranean*, *Mexican / Tex-Mex*, *Asian-inspired*, *Comfort / American*,
   *Italian*, *Surprise me / mix it up*. (multiSelect: true)
4. **Effort level** — "How much cooking effort?" Options: *Quick (≤30 min)*,
   *Balanced*, *I like to cook*, *Mostly meal-prep / batch*. (multiSelect: false)
5. **Budget & pantry** — "Budget sensitivity, and do you already have staples?"
   Options: *Budget-friendly, have basic staples*, *Budget-friendly, buy everything*,
   *No budget limit, have staples*, *No budget limit, buy everything*.
   (multiSelect: false)

If the user gives free-text answers instead, just use them. Only re-ask if something
essential (people, days, hard restrictions) is genuinely missing.

## Step 2 — Build the meal plan

From the answers, design `N` dinners. For each meal give:
- A short name (e.g. "Sheet-pan lemon chicken + veggies")
- ~1-line description and approx cook time
- The ingredient list with realistic quantities scaled to servings

Rules:
- **Reuse ingredients across meals** to cut waste and cost (e.g. one bunch cilantro,
  one tub yogurt used twice). Note shared items.
- Respect every dietary restriction — these are hard constraints, not preferences.
- If they said "have staples," assume salt, pepper, oil, common spices, basic
  condiments are already owned — don't add them to the cart.
- Honor the effort level (quick = fewer steps / pre-cut items okay).

Present the plan as a compact markdown summary (meals + a consolidated shopping list)
**before** touching the cart, so the user can eyeball it.

## Step 3 — Confirm, then fill the cart

After showing the plan, confirm with the user (a quick "Want me to load this into
Instacart?"). If they already said "just order it" / "fill my cart," skip straight to
adding.

Then call `mcp__Instacart__cart` with `quick_add_search_queries`:
- One entry per distinct grocery item from the **consolidated** list (don't add the
  same item twice across meals — sum the quantities).
- `query` = product name / brand / variety **only**. No sizes, weights, or units in
  the query (e.g. `{"query": "boneless chicken thighs", "quantity": 2}`, not
  `"2 lb chicken"`).
- `quantity` = number of packages/units to add (integer ≥ 1). Translate recipe
  amounts into reasonable package counts.
- If the user named a retailer, pass `retailer_name`. Otherwise omit it and let the
  cart widget prompt them to pick a store.

For items sold by weight where the exact cut/amount matters (steak, deli, fish), you
may use `search_products` first to show options, then add the chosen `product_id` via
`item_updates`.

## Step 4 — Hand off to checkout

The cart tool returns a stateful widget and a checkout URL. Tell the user:
- The plan is loaded and which store (or that they need to pick one in the widget).
- They can tweak quantities or swap items right in the widget.
- Prices are shown to them in the widget (you can't see prices — never invent or
  promise totals).
- Give them the checkout link to complete the order.

## Notes & guardrails

- **You cannot see prices.** Don't quote totals or claim something fits a dollar
  budget — speak to budget only via ingredient choices (cheaper cuts, store brands).
- The cart widget is stateful; if the user changed the store or items there, trust the
  widget state over your last tool response.
- Don't place the order for them — stop at a ready-to-checkout cart unless they
  explicitly ask you to proceed further (Instacart checkout is theirs to complete).
- Keep the intake to a single round of questions when you can; speed is the point.

## Quick example

User: "Plan me 3 vegetarian dinners for 2, quick to make, fill my cart at Wegmans."

1. Skip intake (they gave people/days/diet/effort/retailer). Maybe confirm nothing
   else needed.
2. Design 3 quick veg dinners, reuse produce.
3. Show plan + consolidated list.
4. `cart(retailer_name="Wegmans", quick_add_search_queries=[...])`.
5. Return checkout link + "tweak in the widget; I can't see prices."
