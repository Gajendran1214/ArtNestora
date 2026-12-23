ArtNestora - Premium Black & Blue Theme Version
=================================

ENNA IRUKKU (What's inside)
- Premium black & blue theme: black header, black-blue logo, search, cart, category strip, dark premium product cards, colourful category accents inside (professional & neat)
- 57 art types: Pencil, Oil, Watercolor, Tanjore, Madhubani, Warli, Kalamkari,
  Digital, Tattoo design, Mehendi, Rangoli, Blood art, Stone art... ellame
- Product page: price, discount, rating, size/medium, delivery date, pincode check
- Cart + Checkout: name, phone, email, address, city, state, pincode, landmark
- My Orders: Placed -> Confirmed -> Packed -> Shipped -> Delivered timeline, cancel option
- Return policy: Ready-made art 7 days return. Custom art-ku mind-change return
  kedayaadhu (artist unga sollradhu pola draw pandraaru, vera yaarukkum vikka mudiyaadhu).
  Aana damaged / wrong item / sonna maadhiri illana claim poda laam - buyer protection.
- Artist live session: schedule panni, stream link (YouTube Live / Google Meet)
  kuduthu, customer chat-la kelvi kekkalaam
- Artist verification: register pandrapo phone, city/state, portfolio link,
  3 sample painting photo links, progress photo, experience, categories,
  original work declaration thevai. Admin ellam check panni Approve /
  More Proof Venom / Reject pannalaam. More proof ketta artist
  /artist-verification page-la marupadiyum submit pannalaam.
  Approve aana artist product page-la "Verified Artist" badge varum,
  first 5 delivered orders varaikum "New Artist" badge-um varum.
- Admin: artist verification, order status change, return approve/reject
- Artist dhaan avanga art-ku price fix pannuvaanga. Seeded paintings/prices illa.
- Commission: painting price-la 20% ArtNestora-ku, 80% artist-ku.
  Example Rs.5,000 sale-na commission Rs.1,000, artist-ku Rs.4,000.
  Delivery charge-la commission illa. Admin dashboard-la commission total,
  artist payout pending theriyum; order Delivered aana apram payout Paid mark pannalaam.
  Artist-ku My Earnings page-la avanga sales/commission/payout theriyum.
  Real payout bank/UPI transfer innum manual dhaan - app record mattum vechukkum.

LOCAL-LA RUN PANDRADHU (Laptop)
1. Zip extract pannu
2. artnestora folder VS Code-la open pannu
3. Terminal > New Terminal
4. pip install flask
5. python website.py
6. Browser-la localhost:5000 open pannu

ADMIN LOGIN
Email: admin@painting.com
Password: admin123
(Deploy pannadhum password maathuradhu nalladhu)

PAYMENT - SAFE-A IRUKKANUM
- Ippo payment DEMO mode: Razorpay keys illana real kaasu cut aagaadhu,
  checkout page-laye "DEMO" nu clear-a kaattum. COD (Cash on Delivery) work aagum.
- Real payment venum-na:
  1. razorpay.com-la account create pannu (KYC thevai)
  2. Settings > API Keys-la Key Id + Key Secret eduthuko
  3. Render dashboard > Artkart service > Environment-la indha rendu add pannu:
     RAZORPAY_KEY_ID = unga key id
     RAZORPAY_KEY_SECRET = unga key secret
  4. Apram online payment real-a work aagum: UPI / Card / Net Banking
- Card details ArtNestora kekkaadhu, store-um pannaadhu. Payment Razorpay
  secure page-la dhaan nadakkum, signature verify pannadhum dhaan order confirm aagum.
- Key Secret yaarukkum anuppaadha, GitHub-la poda koodaadhu. Environment-la mattum podanum.

DEPLOY (GitHub + Render) - DEPLOY.txt paarunga


PHOTO UPLOADS: Sample paintings, progress photo, profile photo, painting photo and damage photo are uploaded directly (no image links). JPG/PNG/WebP, each under 10 MB; photos are resized and stored in the database.
