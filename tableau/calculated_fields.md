# Tableau calculated fields

Create each one with **Analysis > Create Calculated Field**, using the name in bold.
Tableau tidies CSV headers automatically (`order_value` becomes **Order Value**), so the
field names below use that form. When both tables have `order_id`, the item table's copy is
called **Order Id (Order Items.csv)**; the formulas below always use the orders table's copy.

Group them into folders in the Data pane (right-click > Folders) to keep things tidy.

**Revenue rule used everywhere:** an order counts as a sale when **Is Revenue Order** = 1
(not canceled or unavailable). Revenue = item prices + freight.

---

## Sales

| Name | Formula | Format |
|---|---|---|
| **Revenue** | `SUM(IF [Is Revenue Order] = 1 THEN [Order Value] END)` | Currency, R$, 0 dp |
| **Orders** | `COUNTD(IF [Is Revenue Order] = 1 THEN [Order Id] END)` | Number, 0 dp |
| **Avg Order Value** | `[Revenue] / [Orders]` | Currency, 2 dp |
| **Freight Revenue** | `SUM(IF [Is Revenue Order] = 1 THEN [Freight Value] END)` | Currency |
| **Freight % of Revenue** | `[Freight Revenue] / [Revenue]` | Percentage, 1 dp |
| **Cancel Rate** | `SUM(IF [Order Status] = "canceled" OR [Order Status] = "unavailable" THEN 1 ELSE 0 END) / COUNT([Order Id])` | Percentage, 1 dp |
| **In Analysis Window** | `[Purchase Date] >= #2017-01-01# AND [Purchase Date] <= #2018-08-31#` | Boolean. Put on Filters = True for trend charts (the first and last months are near-empty) |

### Year-on-year headline (Jan to Aug, the months both years cover)

| Name | Formula |
|---|---|
| **Revenue Jan-Aug 2017** | `SUM(IF [Is Revenue Order] = 1 AND YEAR([Purchase Date]) = 2017 AND MONTH([Purchase Date]) <= 8 THEN [Order Value] END)` |
| **Revenue Jan-Aug 2018** | `SUM(IF [Is Revenue Order] = 1 AND YEAR([Purchase Date]) = 2018 AND MONTH([Purchase Date]) <= 8 THEN [Order Value] END)` |
| **Revenue YoY Growth** | `[Revenue Jan-Aug 2018] / [Revenue Jan-Aug 2017] - 1` (Percentage, 0 dp) |

For month-over-month growth on a line chart, use a quick table calculation instead:
right-click **Revenue** on the shelf > Quick Table Calculation > Percent Difference.

### Metric switcher (parameter)

1. Create parameter **Select Metric**: String, list of values `Revenue`, `Orders`, `Avg Order Value`, `Customers`.
2. Calculated field **Selected Metric**:

```
CASE [Select Metric]
  WHEN "Revenue"         THEN [Revenue]
  WHEN "Orders"          THEN [Orders]
  WHEN "Avg Order Value" THEN [Avg Order Value]
  WHEN "Customers"       THEN [Customers]
END
```

3. Right-click the parameter > Show Parameter. Use **Selected Metric** on the monthly trend.

---

## Products and sellers (item table)

| Name | Formula | Format |
|---|---|---|
| **Product Revenue** | `SUM(IF [Item Is Revenue] = 1 THEN [Price] END)` | Currency |
| **Items Sold** | `SUM([Item Is Revenue])` | Number |
| **Avg Item Price** | `[Product Revenue] / [Items Sold]` | Currency, 2 dp |
| **Category Revenue Share** | `[Product Revenue] / TOTAL([Product Revenue])` | Percentage. Table calc: compute using Product Category |
| **Cumulative Revenue Share** | `RUNNING_SUM([Product Revenue]) / TOTAL([Product Revenue])` | Percentage. Sort categories by Product Revenue descending |
| **Category Rank** | `RANK([Product Revenue])` | Table calc |
| **Active Sellers** | `COUNTD(IF [Item Is Revenue] = 1 THEN [Seller Id] END)` | Number |

---

## Delivery

| Name | Formula | Format |
|---|---|---|
| **Delivered Orders** | `SUM([Is Delivered])` | Number |
| **Late Orders** | `SUM(IF [Delivery Status] = "Late" THEN 1 ELSE 0 END)` | Number |
| **Late Delivery Rate** | `[Late Orders] / [Delivered Orders]` | Percentage, 1 dp |
| **On-time Delivery Rate** | `1 - [Late Delivery Rate]` | Percentage, 1 dp |
| **Avg Delivery Days** | `AVG(IF [Is Delivered] = 1 THEN [Delivery Days] END)` | Number, 1 dp |
| **Avg Promised Days** | `AVG(IF [Is Delivered] = 1 THEN [Estimated Days] END)` | Number, 1 dp |
| **Late Rate Status** | `IF [Late Delivery Rate] <= 0.07 THEN "On target" ELSEIF [Late Delivery Rate] <= 0.10 THEN "Watch" ELSE "Off target" END` | Use on Colour **and** Shape so status is never colour alone |

In the Data pane, right-click **Delay Bucket** > Default Properties > Sort > Field
**Delay Bucket Order**, ascending, so buckets run from "10+ days early" to "8+ days late".

---

## Reviews

| Name | Formula | Format |
|---|---|---|
| **Avg Review Score** | `AVG([Review Score])` | Number, 2 dp |
| **Reviewed Orders** | `COUNT([Review Score])` | Number |
| **% 5-Star Reviews** | `SUM(IF [Review Score] = 5 THEN 1 ELSE 0 END) / [Reviewed Orders]` | Percentage |
| **% Negative Reviews** | `SUM(IF [Review Score] <= 2 THEN 1 ELSE 0 END) / [Reviewed Orders]` | Percentage |

---

## Customers and retention

| Name | Formula | Format |
|---|---|---|
| **Customers** | `COUNTD(IF [Is Revenue Order] = 1 THEN [Customer Unique Id] END)` | Number |
| **New Customers** | `COUNTD(IF [Customer Order Number] = 1 THEN [Customer Unique Id] END)` | Number |
| **Returning Customers** | `COUNTD(IF [Customer Order Number] > 1 THEN [Customer Unique Id] END)` | Number |
| **Returning Customer Rate** | `[Returning Customers] / [Customers]` | Percentage, 2 dp |
| **Lifetime Repeat Rate** | `COUNTD(IF [Customer Type] = "Repeat" THEN [Customer Unique Id] END) / COUNTD(IF [Customer Type] <> "No completed order" THEN [Customer Unique Id] END)` | Percentage, 1 dp |
| **Revenue per Customer** | `[Revenue] / [Customers]` | Currency |
| **Cohort Size** | `{ FIXED [Cohort Month] : COUNTD(IF [Months Since First] = 0 THEN [Customer Unique Id] END) }` | Number |
| **Cohort Retention** | `COUNTD(IF [Is Revenue Order] = 1 THEN [Customer Unique Id] END) / MIN([Cohort Size])` | Percentage, 2 dp |

**Cohort note:** a FIXED expression ignores normal filters. On the cohort sheet, either don't
filter by date, or right-click the filter > **Add to Context** so the cohort size respects it.
Convert **Months Since First** to Discrete (right-click > Convert to Discrete) before using it
as columns.
