# Three-minute demo script

Target length: 3 minutes of talking and clicking. Timings are cumulative and assume the
application is already running at https://paoffice.duckdns.org/karobar with the demo sandbox
number attached.

Before you start:

- Open two browser windows: one normal, one in a private window for the second account.
- Have a printed supplier invoice ready to photograph, or a photo of a sheet of paper with item
  names, quantities and rates written on it. Use a real JPEG or PNG file. The simulator accepts
  JPEG, PNG and WebP images of at most 8 MB and checks the file signature, so a renamed or
  truncated file is rejected. The point is that the vision model reads the lines.
- Know the three demo items and their prices, because the judge may ask: Basmati Rice 5kg, Rs
  1,850 per bag, 24 in stock; Cooking Oil 3L, Rs 1,120 per bottle, 9 in stock; White Sugar 1kg,
  Rs 150 per kg, 40 in stock. All are demo items.

The demo number is a sandbox number with status `demo`. It never calls the WhatsApp Cloud API,
so every reply in this script is recorded and shown in the simulated conversation rather than
sent to a phone. The agent, the tools, the approvals and the activity feed behave the same way
they would on a connected number.

## 0:00 to 0:25, sign up and attach the WhatsApp number

1. Go to the sign-up page.
2. Fill in email, password, full name and the business name, for example "Al-Noor Kiriana".
3. Submit.
4. On the WhatsApp step, pick the demo sandbox number from the list and continue.

Say: "This is the whole setup. The owner signs up, attaches the WhatsApp number the shop already
uses, and the system builds the back office around it."

Fallback: if the number list does not load, the demo environment's channel row is missing. Open
the dashboard directly, which still works with the seeded channel, and note that the attachment
is a configuration change in this build. If sign-up itself fails, use a second browser window
that has already signed up.

## 0:25 to 0:45, choose the kiriana template

5. On the template picker, show the four templates and pick "Kiriana & Grocery".
6. The dashboard appears with four modules: Inventory, Orders, Receipts, Supplier Reorders, with
   demo records in each.

Say: "I picked a template and the dashboard now has the modules this kind of shop needs. Nothing
about these four tables is hardcoded. If I pick a different template later, the whole site
changes shape."

Fallback: if provisioning is slow, the dashboard renders empty for a second and then fills in.
Wait and point at the activity feed line "Kiriana & Grocery workspace is ready" when it lands.

## 0:45 to 1:25, a customer message becomes a real order

7. Open the simulator panel. Send the Roman Urdu message:

   ```
   Mujhe 2 bag basmati rice 5kg aur 3 bottle cooking oil chahiye, bill bhej dein
   ```

8. The reply appears in the simulated conversation. It is in Roman Urdu, repeats the items, the
   quantities and the total, and confirms that the two items are in stock.
9. Switch to the dashboard activity feed. The tool calls appear one after another, in order:
   `list_records` on inventory, then `create_order`. Open the Orders module and the new order
   is there. Open Inventory and the rice quantity has dropped from 24 to 22 and the oil from 9 to
   6. A receipt record exists in Receipts.

Say: "One message. The agent read the stock, checked it, wrote the order, decremented the
inventory and issued a receipt. The owner did not type anything."

10. For contrast and for the English case, send:

    ```
    Do you have basmati rice 5kg in stock? What is the price?
    ```

    The reply is in English and quotes Rs 1,850 from the inventory record rather than from
    memory.

Fallback: if the model is slow, the simulator still records the inbound message and the reply
arrives within a few seconds; keep talking over it. If the model does not answer at all, switch
`LLM_PROVIDER` to `scripted` and restart, which returns the same conversation from a fixed
script. The tool calls already shown in the feed are real either way, because the seeded order
and the decremented stock are in the database.

## 1:25 to 1:50, a photo of an invoice updates the inventory

11. Use the simulator's media upload to send the invoice photo. The demo number does not receive
    pictures from WhatsApp, so the upload in the simulator panel is the way to send one.
12. The agent reads the photo. Open the conversation: the photo is shown in the thread with the
    text that was read from it underneath, for example three lines with item, quantity, unit and
    rate.
13. The agent applies the lines with `adjust_stock`. Open Inventory and show the changed
    quantity for one of the items. If the batch is large enough to cross the approval threshold,
    the agent queues an approval instead of writing, which is the next section.
14. Show that the media row keeps both the extracted text and the structured JSON with the photo,
    so the owner can check the reading against the picture.

Say: "The supplier sends a photo of the invoice. The agent reads the lines, writes them into
stock, and the dashboard keeps the photo next to the result so the owner can check it."

Fallback: if the vision model is slow or unavailable, open the media record that was created
during a previous run and show the stored extracted text and structured JSON next to the photo.
The stored data is real output from the same code path. If there is no stored record, upload the
image directly, which proves the storage and the display even without the extraction.

## 1:50 to 2:15, approve a queued action

15. Send a message that needs a human decision. Use the simulator, from a different sender
    name so it reads as a supplier-side request:

    ```
    Stock mein 40 bottle cooking oil add kar dein, delivery aaj
    ```

16. The agent does not write the stock. It queues an approval titled "Large stock change needs
    approval", because 40 bottles is above the approval threshold of 25. Open the approvals
    queue and show the pending item with its summary, its kind, its payload and the empty
    result field.
17. Click Approve and add a note: "Approved for next delivery".
18. The approval moves to approved, the executor matches the inventory item by its sku or its
    title, the 40 bottles are added, the result is stored, and the activity feed shows the
    decision and what it changed. Open Inventory and show the oil quantity is 40 higher than
    before.

Say: "Money, messages to other numbers and large stock writes never happen on their own. The
agent proposes, the owner decides, and the decision is written down."

Fallback: if the agent does not queue an approval for the wording used, ask the owner to open the
approvals queue directly. If the queue is empty, trigger a stock write above
`APPROVAL_STOCK_THRESHOLD` with the same message. If that still produces nothing, show
a pre-seeded pending approval from a previous run and approve it; the execution and recording path
is the same. If an execution fails, the approval is marked failed with the error and can be
approved again.

## 2:15 to 2:45, a second account, a different site

19. Switch to the private browser window. Sign up a second business, for example "Sana Beauty
    Studio".
20. Attach the demo sandbox number and pick "Clinic & Salon".
21. The dashboard now shows Appointments, Staff and Reminders. There is no Inventory module, and
    the activity feed shows the clinic workspace being provisioned.

Say: "Same application, same code, different shape. The template chose the modules and the
agent's tools. There is no per-template code path."

Fallback: if the second signup is slow, sign up the second account before the demo starts and
just log in. If provisioning fails, refresh the dashboard: modules and agent config are written
in one commit, so a refresh shows a consistent state.

## 2:45 to 3:00, close

Say one sentence on each of these, do not read them: the business it is for, the problem it
solves, and the safety rule that a human approves risky actions.

Then stop. Do not scroll through the code during the demo; a judge who wants the code can open
the repository.
