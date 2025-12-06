# Spline Assignment Workflow

## How to Assign Splines to Spline Sets

Red Atlas uses a **right-click context menu** system for assigning splines to spline sets, not checkboxes.

### Step-by-Step Instructions

1. **Select the Spline** in the viewport:
   - Click on the spline you want to assign
   - The spline should highlight to show it's selected

2. **Right-Click on the Spline Set** in the Spline Sets panel:
   - Locate the spline set you want to assign to (e.g., "Paths")
   - **Right-click** on that spline set name

3. **Choose "Assign Selected Spline"** from the context menu:
   - A context menu will appear with several options
   - Click "Assign Selected Spline"

4. **Verify Assignment**:
   - The spline set name should update to show the count: "Paths (1)"
   - The spline color in the viewport should change to match the set's color

### Example: Assigning Path Spline for Distance from Path

If you want to use "Distance from Path" as an alpha source:

1. Draw a spline using the Draw tool
2. Select it (click on it in viewport)
3. Right-click on "Paths" spline set in Spline Sets panel
4. Choose "Assign Selected Spline"
5. In Intensity Layer panel → Alpha Source:
   - Set source type to "Distance from Path"
   - Select "Paths" from the Spline Set dropdown
   - Set min/max values (e.g., 0-500 pixels)
6. Click "Visualize Alpha Channel" to see the effect

### Context Menu Options

When you right-click on a spline set, you'll see:
- **Rename...** - Change the set name
- **Change Color...** - Change the color for all splines in this set
- **Assign Selected Spline** - Add the currently selected spline to this set
- **Delete** - Remove the entire spline set

### Troubleshooting

**"Distance from Path not working"**

Check debug output for:
```
[DISTANCE_FROM_PATH] Splines in this set: 0
```

This means no splines are assigned to the selected set. Follow the assignment workflow above.

**"I don't see a checkbox"**

Correct - there is no checkbox. Assignment is done via right-click context menu on the spline set, not via a checkbox on the spline itself.

**"How do I know which set a spline is in?"**

- The spline will be colored according to its set's color in the viewport
- The spline set list shows the count of splines: "Paths (1)"

### Multiple Splines in One Set

You can assign multiple splines to the same set:

1. Draw first spline → Select → Right-click set → Assign
2. Draw second spline → Select → Right-click set → Assign
3. The set will show "Paths (2)"
4. Distance from Path will use the **closest distance to any spline** in the set

This is useful for complex path networks where you want all paths to act as one combined distance field.
