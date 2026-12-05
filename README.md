# Web Billing and Inventory Management with ML Integration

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
- Firebase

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
docker build -t inventory-management-app .
```

Run it with Firebase credentials supplied by a service-account JSON file:

```bash
docker run --rm -p 5000:5000 \
  -e ADMIN_EMAIL="admin@example.com" \
  -e ADMIN_PASSWORD="change-me" \
  -e FIREBASE_API_KEY="your-firebase-api-key" \
  -v "$PWD/velur_spun_pipes-main/backend/serviceAccountKey.json:/app/backend/serviceAccountKey.json:ro" \
  inventory-management-app
```

Open `http://localhost:5000`. The frontend and `/api/*` endpoints are served by the
same container. Never bake credentials into the Docker image.
