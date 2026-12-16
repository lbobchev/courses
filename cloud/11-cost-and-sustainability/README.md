# Cost and Sustainability for Cloud Native Systems: FinOps, FOCUS, and SCI

> **Level:** Intermediate · **Time:** 5-6 hours · **Tested with:** Python 3.13 (standard library only); FOCUS columns as in specification 1.2; FinOps Framework (page of 2026-12-16)

## What you will build

You build a small cost analyzer. It reads a billing file in the FOCUS format. It then does four jobs:

1. It groups the cost by a tag, for example `team`, and shows the cost with no tag in an `unallocated` bucket.
2. It computes the cost for each 1000 requests (a unit cost).
3. It suggests new CPU and memory requests from usage samples (rightsizing).
4. It computes a Software Carbon Intensity (SCI) score.

The billing file is a CSV fixture. You need no cloud account and no network.

## What you will learn

- Describe the FinOps Framework: principles, phases, and domains.
- Read a FOCUS billing file and know the main columns.
- Allocate cost with tags and explain why untagged cost is a risk.
- Compute a unit cost and explain why it is better than the total cost.
- Rightsize a workload from percentile data.
- Describe autoscaling, commitments, and spot capacity.
- Compute the SCI score and name ways to lower it.

## Before you start

Prerequisites (skills):

- You can read a CSV file and write Python functions.
- You know what a percentile is.
- You know what a CPU request is in a container platform, at a basic level.

Setup:

1. Install Python 3.13 or newer and `make`.
2. Open a terminal in the `project` folder.
3. Run the tests.

```sh
cd project
make test
make clean
```

## 1. Why cloud cost is an engineering topic

In a data center you buy hardware once. In the cloud you pay for what you use, and every engineer can start a resource. A design decision, such as a chatty service or an oversized database, becomes a bill at the end of the month.

The practice that handles this is **FinOps**. It joins engineering, finance, and business teams. They make decisions on cloud use with data. The aim is not the lowest cost. The aim is the best value for each unit of spend.

Three facts guide the practice:

- The cost data must reach the engineers who cause the cost.
- A cost with no owner does not go down.
- A cheap system that is slow or unsafe has a hidden cost.

## 2. The FinOps Framework

The FinOps Foundation publishes the **FinOps Framework** under the CC BY 4.0 license. The foundation asks you to give credit when you reuse it. The framework has these parts.

### Principles

The page lists six principles:

1. Teams collaborate.
2. Business value drives technology decisions.
3. Everyone owns their technology usage.
4. FinOps data is accessible, timely, and accurate.
5. FinOps is enabled centrally.
6. Teams take advantage of the variable cost model of the cloud.

### Phases

The framework has three phases. A team goes around them again and again:

- **Inform.** Make the cost visible and allocate it.
- **Optimize.** Find and use the savings.
- **Operate.** Make the practice part of the daily work, with goals and governance.

### Scopes

A **scope** is a segment of spend that is tied to a business view, for example a product, a cost center, or an environment. A practice can run at several scopes.

### Domains and capabilities

| Domain | Capabilities (from the framework page) |
|---|---|
| Understand Usage and Cost | Data Ingestion, Allocation, Reporting and Analytics, Anomaly Management |
| Quantify Business Value | Planning and Estimating, Forecasting, Budgeting, KPIs and Benchmarking, Unit Economics |
| Optimize Usage and Cost | Architecting and Workload Placement, Usage Optimization, Rate Optimization, Licensing and SaaS, Sustainability |
| Manage the FinOps Practice | Executive Strategy Alignment, Practice Operations, Governance, Policy and Risk, Education and Enablement, Invoicing and Chargeback, Assessment, Automation, Tools and Services, Intersecting Disciplines |

This module covers Allocation, Unit Economics, Usage Optimization, Rate Optimization, and Sustainability.

## 3. The FOCUS specification

Each cloud provider names its billing columns in its own way. This makes a multi-cloud view hard. The **FinOps Open Cost and Usage Specification (FOCUS)** defines one set of columns and rules for billing data.

At the check date, the FOCUS site links to **specification v1.5**. The site notes that vendors still publish data in versions 1.0 to 1.4. The fixture of this module uses column names that the spec version 1.2 column list contains. The column names exist in the later versions too. This was not checked in each version.

The columns that this module uses:

| Column | Meaning |
|---|---|
| `ChargePeriodStart`, `ChargePeriodEnd` | The time range of the charge |
| `BillingCurrency` | The currency of the cost columns |
| `ChargeCategory` | The kind of charge, for example usage, purchase, or tax |
| `ServiceName` | The service that the charge belongs to |
| `ResourceId` | The resource that has the charge |
| `BilledCost` | The cost that the invoice shows |
| `EffectiveCost` | The cost after amortization of commitments and discounts |
| `ConsumedQuantity`, `ConsumedUnit` | The usage amount and its unit |
| `Tags` | The tags of the resource, as a JSON object in a text field |

Which cost column do you use? `BilledCost` matches the invoice. `EffectiveCost` spreads the up-front payments over the usage, so it is the better base for allocation to teams. The project uses `EffectiveCost`.

The fixture is a **subset** of the columns. A real FOCUS file has many more columns, for example 69 in the primary dataset on the FOCUS home page. Never write a parser that depends on the order of columns. Read by name.

Use `Decimal` for money. A float adds small errors, and cost totals must add up exactly.

## 4. Cost allocation with tags

**Allocation** means to assign each cost to an owner. The common tool is a **tag** (AWS and Azure say tag, Google Cloud says label): a key and a value on a resource, for example `team=payments`.

Rules for a good tag policy:

1. Choose a small set of **required keys**, for example `team`, `env`, and `cost-center`.
2. Set the tags in the infrastructure code, so that a person does not type them.
3. Enforce the policy with a check on every change. A check on the plan is cheaper than a clean-up later.
4. Use fixed lowercase values from a list. `Payments`, `payments`, and `payment` are three values.
5. Report the cost with no valid tag. This is the **unallocated** share.

The unallocated share is a quality measure of your data. Set a goal, for example under 5 percent, and track it every week.

Some costs have no tag by nature: taxes, support plans, and shared network costs. Allocate them with a rule, for example proportional to usage. State the rule in writing.

The function `cost_by_tag` in the project makes this report. An important property: the buckets add up to the total. A test checks it. If the sum of the buckets differs from the total, the report hides money.

## 5. Unit economics

A rising total cost can be good news. If the number of customers doubles, the cost can rise and the cost for each customer can fall. The total does not tell you.

A **unit cost** divides the cost by a business measure: the cost for each 1000 requests, for each active user, or for each order. Choose a unit that the business understands and that grows with value.

```python
def unit_cost(total, requests, per=1000):
    units = Decimal(requests) / Decimal(per)
    return (total / units).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
```

With the fixture: the total is 490.50 EUR, and a month of 2,452,500 requests gives 0.2000 EUR for each 1000 requests.

Use the unit cost in three ways: to see a trend, to compare two versions of a service, and to forecast the cost of growth.

## 6. Rightsizing

Teams often request more CPU and memory than they use. They fear an outage. The cost of the unused part is real, because the scheduler reserves the requested amount.

**Rightsizing** sets the request near the real need, plus headroom. The method:

1. Collect usage samples over a long enough time, such as two weeks. Include peaks of a week and of a month if your load has them.
2. Take a **high percentile**, not the average. The average hides peaks.
3. Add **headroom**, for example 20 percent.
4. Round up. Compare with the current request.

The project uses the 95th percentile for CPU and the 99th for memory. This is a design choice. CPU is compressible: a container that wants more CPU than it has gets slower. Memory is not compressible: a container that uses more memory than its limit is stopped. So memory needs the higher percentile.

The **nearest-rank** percentile of `n` samples and a percent `p` is the value at position `ceil(p * n / 100)` in the sorted list:

```python
def percentile(samples, p):
    ordered = sorted(samples)
    rank = max(1, -(-(p * len(ordered)) // 100))
    return ordered[min(rank, len(ordered)) - 1]
```

The code `-(-a // b)` is a ceiling division with integers. It avoids float errors.

The result for each resource is an action: `downsize` when the recommendation is under 70 percent of the request, `upsize` when it is above the request, and `keep` in between. The wide `keep` band stops constant small changes.

Do not apply a recommendation blindly. Check the quality of service after a change. Use a stage of production traffic first.

## 7. Autoscaling

Autoscaling changes the capacity when the load changes. Four tools appear in Kubernetes platforms.

| Tool | What it changes | Basis |
|---|---|---|
| Horizontal Pod Autoscaler (HPA) | The number of Pods | Metrics: CPU, memory, custom, object, external |
| Vertical Pod Autoscaler (VPA) | The CPU and memory requests of Pods | Usage history |
| KEDA | The number of Pods, also to zero | Events, for example the length of a queue |
| Node autoscalers | The number of nodes | Pods that cannot be scheduled, and idle nodes |

The Kubernetes documentation for HPA gives this rule. About every 15 seconds the controller computes:

```
desiredReplicas = ceil[ currentReplicas * ( currentMetricValue / desiredMetricValue ) ]
```

The controller skips a change when the ratio is close to 1 (10 percent tolerance by default). For a scale down, it uses the highest recommendation of a recent window (300 seconds by default). This stops flapping. The API version is `autoscaling/v2`.

```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: web-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: web
  minReplicas: 2
  maxReplicas: 10
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
```

Important points:

- A utilization target is a percent of the **request**. A Pod with no request gives the HPA nothing to compute. Rightsizing and HPA depend on each other.
- Do not let HPA and VPA act on the same CPU or memory metric of one workload.
- Set a `maxReplicas`. A bug or an attack can otherwise scale to a very large bill.
- KEDA and the node autoscalers are not confirmed on their official pages in this module. Read their documentation before you use them.

## 8. Commitments and spot capacity

The provider offers lower prices in return for a promise or for flexibility.

- **Commitment discounts.** You promise a level of spend or usage for one or three years. In return you get a lower rate. The risk is that you do not use the commitment. Commit only to a stable base load that you measured after rightsizing.
- **Spot (preemptible) capacity.** You use spare capacity at a large discount. The provider can take it back on short notice. Use it for work that can stop and restart: batch jobs, build workers, and stateless services with enough spare copies.

A sound order: first remove waste, then rightsize, then commit to the base, then use spot for the flexible part. If you commit first, you commit to waste.

In FOCUS data, commitment discounts change `EffectiveCost`. That is why `BilledCost` and `EffectiveCost` differ in the fixture for the first row.

## 9. Carbon awareness

Software uses electricity, and the electricity has a carbon cost that depends on where and when you run it. A grid with much wind and solar power at noon has a lower **carbon intensity** than the same grid at night.

Three levers:

1. **Use less.** Less compute means less energy. Rightsizing and efficient code help the bill and the carbon together.
2. **Use cleaner energy.** Choose a region with a low carbon intensity, when latency and data rules permit.
3. **Use energy at a better time.** Move flexible work, such as a batch job, to a time with cleaner power.

The FinOps Framework lists Sustainability as a capability in the Optimize Usage and Cost domain. So cost and carbon belong to the same practice.

## 10. The Software Carbon Intensity score

The Green Software Foundation defines the **Software Carbon Intensity (SCI)**. The formula, from the specification site:

```
SCI = ((E * I) + M) per R
```

- `E` is the energy that the software system consumes, in kilowatt-hours (kWh).
- `I` is the carbon intensity of the electricity in the region, in grams of CO2 equivalent for each kWh.
- `M` is the part of the embodied emissions of the hardware that you assign to the software, in grams of CO2 equivalent.
- `R` is the **functional unit**: how the application scales, for example for each user, for each API call, or for each training run.

The first part, `E * I`, is the operational emission. The result is in grams of CO2 equivalent for each `R`.

Example: `E` = 0.5 kWh, `I` = 400 g/kWh, `M` = 50 g, and `R` = 1000 requests. Then `(0.5 * 400 + 50) / 1000` = 0.25 g for each request.

The Green Software Foundation says that the SCI specification became an ISO standard (article dated 25 April 2024). The specification page itself does not give an ISO number, and this module did not confirm the number "ISO/IEC 21031". The SCI is a rate, not a total. It lets you compare two versions of a service. It is not an offset and not a carbon-neutral claim.

Collect `E` from measurements, a model, or the provider's carbon data. Each method has an uncertainty. State your method with the number.

## 11. The code in the project

```python
def cost_by_tag(rows, key):
    totals = {}
    for row in rows:
        value = row["Tags"].get(key) or UNALLOCATED
        totals[value] = totals.get(value, Decimal(0)) + row["EffectiveCost"]
    return totals
```

Design points:

- **Parse once.** `read_focus` converts the text to `Decimal` and the tags to a dictionary at the border. The other functions then use clean data.
- **Empty is missing.** `or UNALLOCATED` treats a missing key and an empty value in the same way.
- **Fail early.** `read_focus` reports missing columns with their names.
- **Pure functions.** Each function gets data and returns data. They are easy to test and to reuse in a job or a report.

## Coming from another language

- **Java:** `Decimal` is `BigDecimal`. `ROUND_HALF_UP` is `RoundingMode.HALF_UP`.
- **JavaScript:** use a decimal library for money. The `number` type is a binary float.
- **C#:** `Decimal` is the same idea as `decimal`.

## Project tasks

Open `project/finops.py`. Run `make test` after each task.

1. **`read_focus`.** Read the CSV. Report missing columns. Convert the costs to `Decimal` and the tags to a dictionary.
2. **`cost_by_tag`.** Sum `EffectiveCost` for each tag value. Use the `unallocated` bucket.
3. **`unit_cost`.** Compute the cost for each `per` requests, rounded to 4 places.
4. **`percentile`.** Write the nearest-rank percentile with integers.
5. **`recommend_rightsize`.** Use `percentile`, add headroom, round up, and decide the action with `_decide`.
6. **`sci`.** Compute `((E * I) + M) per R` as a `Decimal`.

## Run the tests

```sh
cd solution
make test
```

The expected last line for `solution` is `20 passed, 0 failed`. The starter in `project` prints `0 passed, 20 failed` before you start.

## Common mistakes

- **Use floats for money.** Use `Decimal` and build it from text.
- **Allocate with `BilledCost`.** An up-front payment then lands in one month. Use `EffectiveCost`.
- **Drop the untagged rows.** The report then shows less than the invoice.
- **Rightsize on the average.** Peaks then cause throttling or out-of-memory stops.
- **Commit before you rightsize.** You buy a discount on waste.
- **Run HPA and VPA on the same metric.** They work against each other.
- **Report a total for the SCI.** The SCI is a rate for one functional unit.

## Going further

1. Add a function that finds the cost of the five largest resources and their share of the total.
2. Add an anomaly check: flag a day with a cost over 2 times the median of the last 7 days.
3. Compute the SCI for two regions with different carbon intensity and compare the two scores.
4. Add the amortization of a one-year commitment and show the difference between `BilledCost` and `EffectiveCost`.
5. Apply an HPA manifest to a test cluster and watch the replicas. This step needs a cluster and is NOT RUN here.

## Verification status

- `make test` in `solution`: `20 passed, 0 failed` (Python 3.13.5).
- `make test` in `project`: `0 passed, 20 failed`; the exit code is not 0.
- The test folders of `project` and `solution` are identical.
- NOT RUN: needs a real FOCUS export from a provider. The fixture is hand-written and uses a subset of columns.
- NOT RUN: needs a Kubernetes cluster. The HPA manifest was not applied.
- Python 3.15: NOT RUN here. The code uses only the standard library.

## Sources

- https://www.finops.org/framework/ — six principles, three phases (Inform, Optimize, Operate), scopes, the four domains and their capabilities, CC BY 4.0 license (checked 2026-12-16).
- https://focus.finops.org/ — the FOCUS specification v1.5 is linked as current; vendors publish versions 1.0 to 1.4; the primary dataset has 69 columns on the page (checked 2026-12-16).
- https://focus.finops.org/focus-specification/v1-2/ — the column titles Billed Cost, Effective Cost, Service Name, Tags, Charge Period Start, Consumed Quantity, Consumed Unit, Resource ID, Charge Category, Billing Currency are in the v1.2 column list; exact data types not confirmed (checked 2026-12-16).
- https://sci.greensoftware.foundation/ — the formula SCI = ((E x I) + M) per R and the meaning of E, I, M, and R; the page does not mention ISO/IEC 21031 (checked 2026-12-16).
- https://greensoftware.foundation/articles/sci-specification-achieves-iso-standard-status/ — SCI version 1.0 became an ISO standard; the article is dated 25 April 2024; no ISO number given (checked 2026-12-16).
- https://kubernetes.io/docs/concepts/workloads/autoscaling/horizontal-pod-autoscale/ — the HPA formula, metric types, `autoscaling/v2`, tolerance, the scale-down window, and the advice on VPA (checked 2026-12-16).
- KEDA, VPA details, node autoscalers, commitment and spot pricing rules, and the unit economics method: not confirmed on an official page in this check.

Content without a source is the author's own design.
