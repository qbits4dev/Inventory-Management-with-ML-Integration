# Cloth Store Billing and Inventory Management

## Description

A smart web-based billing and inventory management system developed to automate business operations, simplify billing processes, improve inventory handling, and enhance decision-making through Machine Learning integration.

The system provides separate admin and customer modules, enabling efficient order processing, billing generation, inventory monitoring, sales tracking, and predictive stock management.

## Features

### Admin Module

- Secure Admin Login
- Dashboard displaying Total Sales, Total Billing, Pending Amounts, and Business Insights
- Customer Management
- Add and Manage Customer Information
- Automatic Customer Data Retrieval during Billing
- Product and Inventory Management
- Add, Delete, and Manage Items
- Billing Creation System
- Product Recommendation Support while Billing
- Order Approval and Rejection Workflow
- Active Order Monitoring
- Dispatch Management
- Sales History Tracking
- PDF Bill Generation
- Business Performance Monitoring

### Customer Module

- Customer Login
- Place Orders
- View Order Status
- Track Approval Status
- Access Order History
- Download Billing PDF

### Machine Learning Integration

- Predictive Stock Analysis
- Inventory Demand Forecasting
- Dataset Enhancement for Improved Prediction
- Intelligent Stock Management Support

## Workflow

1. Customer places an order
2. Admin reviews submitted orders
3. Order is approved or rejected
4. Approved orders move for dispatch
5. Billing is generated
6. Sales records are maintained
7. Machine Learning predicts future stock requirements

## Tech Stack

### Frontend
- HTML
- CSS
- JavaScript

### Backend
- Python
- Flask

### Database
- SQLite

### Machine Learning
- Random Forest
- GAN (Generative Adversarial Network)

## Screenshots

- Dashboard
- Customer Management
- Billing System
- Inventory Module
- Sales History
- Stock Prediction Module

## Contributors

Developed collaboratively as a team project.

## Future Improvements

- Advanced analytics capabilities
- Enhanced business insights
- Improved stock prediction accuracy
- Additional automation functionalities

## Docker deployment

The repository includes a single `Dockerfile` that builds the React frontend and runs
the Flask/Gunicorn backend in one container. No Docker Compose file is used.

Build the image:

```bash
docker build -t bonagiri-cloth-store .
```

Run it with a local admin account and a persistent SQLite volume:

```bash
docker volume create bonagiri-cloth-store-data

docker run --rm -p 5000:5000 \
  -e ADMIN_EMAIL="admin@example.com" \
  -e ADMIN_PASSWORD="AdminPass123!" \
  -v bonagiri-cloth-store-data:/app/data \
  bonagiri-cloth-store
```

Open `http://localhost:5000`. The frontend, Flask API, and SQLite database all
run inside the same container. The SQLite file is stored at
`/app/data/inventory.db`. No Firebase account or cloud database is required.

## Coolify deployment

Deploy this repository using the root `Dockerfile`, expose container port `5000`,
and mount a persistent volume at `/app/data`.

For a demo deployment, no admin environment variables are required. The container
defaults to:

- Email: `admin@example.com`
- Password: `AdminPass123!`

To use different credentials, set `ADMIN_EMAIL` and `ADMIN_PASSWORD` in Coolify.
After changing those variables, redeploy and use the values configured in Coolify.
