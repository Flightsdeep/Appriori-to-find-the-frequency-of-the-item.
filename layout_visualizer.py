import plotly.graph_objects as go
import numpy as np
from typing import List, Dict
from store_layout import StoreLayout, ShelfLocation

class LayoutVisualizer:
    def __init__(self, store_layout: StoreLayout):
        self.store_layout = store_layout

    def create_heatmap_visualization(self, product_catalog: Dict = None) -> go.Figure:
        """Create an interactive heatmap visualization of the store layout"""
        # Combine traffic and association heatmaps
        combined_heatmap = (self.store_layout.traffic_heatmap + 
                          self.store_layout.association_heatmap) / 2

        # Create the base heatmap
        fig = go.Figure(data=go.Heatmap(
            z=combined_heatmap,
            colorscale='RdBu',
            showscale=True,
            name='Traffic & Associations'
        ))

        # Add shelf rectangles
        for shelf in self.store_layout.shelves:
            fig.add_shape(
                type="rect",
                x0=shelf.x,
                y0=shelf.y,
                x1=shelf.x + shelf.width,
                y1=shelf.y + shelf.height,
                line=dict(color="black", width=2),
                fillcolor="rgba(255, 255, 255, 0.5)"
            )
            
            # Add product labels if available
            if shelf.product_id and product_catalog:
                product = product_catalog.get(shelf.product_id, {})
                product_name = product.get('name', shelf.product_id)
                fig.add_annotation(
                    x=shelf.x + shelf.width/2,
                    y=shelf.y + shelf.height/2,
                    text=product_name,
                    showarrow=False,
                    font=dict(size=10)
                )

        # Update layout
        fig.update_layout(
            title="Store Layout Heatmap",
            xaxis_title="Width",
            yaxis_title="Height",
            width=1000,
            height=600,
            showlegend=True
        )

        return fig

    def create_traffic_flow_visualization(self) -> go.Figure:
        """Create a visualization of traffic flow patterns"""
        # Calculate traffic flow directions using gradients
        gy, gx = np.gradient(self.store_layout.traffic_heatmap)
        
        # Create a downsample of the flow field for better visualization
        skip = 2
        y, x = np.mgrid[0:self.store_layout.height:skip, 0:self.store_layout.width:skip]
        
        # Create the flow visualization
        fig = go.Figure()
        
        # Add the base heatmap
        fig.add_trace(go.Heatmap(
            z=self.store_layout.traffic_heatmap,
            colorscale='Viridis',
            showscale=True,
            name='Traffic Density'
        ))
        
        # Add flow arrows
        fig.add_trace(go.Cone(
            x=x.flatten(),
            y=y.flatten(),
            u=gx[::skip, ::skip].flatten(),
            v=gy[::skip, ::skip].flatten(),
            name='Traffic Flow',
            showscale=False,
            sizeref=0.5
        ))

        # Add shelf rectangles
        for shelf in self.store_layout.shelves:
            fig.add_shape(
                type="rect",
                x0=shelf.x,
                y0=shelf.y,
                x1=shelf.x + shelf.width,
                y1=shelf.y + shelf.height,
                line=dict(color="black", width=2),
                fillcolor="rgba(255, 255, 255, 0.3)"
            )

        # Update layout
        fig.update_layout(
            title="Store Traffic Flow Analysis",
            xaxis_title="Width",
            yaxis_title="Height",
            width=1000,
            height=600,
            showlegend=True
        )

        return fig

    def create_roi_visualization(self, product_catalog: Dict) -> go.Figure:
        """Create visualization of ROI metrics for different store areas"""
        # Calculate ROI scores for each shelf
        roi_data = []
        for shelf in self.store_layout.shelves:
            if shelf.product_id and shelf.product_id in product_catalog:
                product = product_catalog[shelf.product_id]
                # Calculate ROI based on traffic score and product price
                roi = shelf.traffic_score * product.get('price', 0) * \
                      (1 + shelf.association_score)  # Boost ROI by association score
                roi_data.append({
                    'x': shelf.x + shelf.width/2,
                    'y': shelf.y + shelf.height/2,
                    'roi': roi,
                    'product': product.get('name', shelf.product_id),
                    'traffic_score': shelf.traffic_score,
                    'association_score': shelf.association_score
                })

        # Create bubble chart
        fig = go.Figure()
        
        # Add bubbles for each shelf
        fig.add_trace(go.Scatter(
            x=[d['x'] for d in roi_data],
            y=[d['y'] for d in roi_data],
            mode='markers',
            marker=dict(
                size=[d['roi'] * 20 for d in roi_data],  # Scale bubble size by ROI
                color=[d['traffic_score'] for d in roi_data],
                colorscale='RdYlBu',
                showscale=True,
                colorbar=dict(title='Traffic Score')
            ),
            text=[f"Product: {d['product']}<br>ROI: ${d['roi']:.2f}<br>Traffic: {d['traffic_score']:.2f}<br>Association: {d['association_score']:.2f}" 
                  for d in roi_data],
            hoverinfo='text',
            name='Product ROI'
        ))

        # Add shelf outlines
        for shelf in self.store_layout.shelves:
            fig.add_shape(
                type="rect",
                x0=shelf.x,
                y0=shelf.y,
                x1=shelf.x + shelf.width,
                y1=shelf.y + shelf.height,
                line=dict(color="black", width=1),
                fillcolor="rgba(255, 255, 255, 0)"
            )

        # Update layout
        fig.update_layout(
            title="Store Layout ROI Analysis",
            xaxis_title="Width",
            yaxis_title="Height",
            width=1000,
            height=600,
            showlegend=True
        )

        return fig