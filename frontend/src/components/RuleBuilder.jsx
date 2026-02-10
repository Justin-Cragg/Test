import React from 'react';
import { Plus, Trash2, CornerDownRight } from 'lucide-react';
import { JOB_FIELDS, CONCIERGE_FIELDS } from '../constants/fields';

const RuleBuilder = ({ condition, onChange, onDelete, depth = 0 }) => {
    // Default empty condition group if undefined
    const currentCondition = condition || { operator: 'AND', conditions: [] };

    const isGroup = 'conditions' in currentCondition;

    // Combine fields and sort
    const ALL_FIELDS = Array.from(new Set([...JOB_FIELDS, ...CONCIERGE_FIELDS])).sort();

    const handleAddCondition = () => {
        const newConditions = [...(currentCondition.conditions || []), { field: '', operator: 'equals', value: '' }];
        onChange({ ...currentCondition, conditions: newConditions });
    };

    const handleAddGroup = () => {
        const newConditions = [...(currentCondition.conditions || []), { operator: 'AND', conditions: [] }];
        onChange({ ...currentCondition, conditions: newConditions });
    };

    const handleUpdateChild = (index, newChild) => {
        const newConditions = [...currentCondition.conditions];
        newConditions[index] = newChild;
        onChange({ ...currentCondition, conditions: newConditions });
    };

    const handleDeleteChild = (index) => {
        const newConditions = currentCondition.conditions.filter((_, i) => i !== index);
        onChange({ ...currentCondition, conditions: newConditions });
    };

    const handleFieldChange = (field, value) => {
        onChange({ ...currentCondition, [field]: value });
    };

    if (isGroup) {
        return (
            <div style={{
                marginLeft: depth * 20 + 'px',
                padding: '10px',
                borderLeft: depth > 0 ? '2px solid rgba(255,255,255,0.1)' : 'none',
                background: depth > 0 ? 'rgba(255,255,255,0.02)' : 'transparent',
                borderRadius: '4px'
            }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '10px' }}>
                    {depth > 0 && <CornerDownRight size={16} color="#94a3b8" />}
                    <select
                        className="input-field"
                        style={{ width: '80px' }}
                        value={currentCondition.operator}
                        onChange={(e) => handleFieldChange('operator', e.target.value)}
                    >
                        <option value="AND">AND</option>
                        <option value="OR">OR</option>
                    </select>
                    <div style={{ display: 'flex', gap: '5px' }}>
                        <button type="button" className="btn-small" onClick={handleAddCondition} title="Add Condition">
                            <Plus size={14} /> Cond
                        </button>
                        <button type="button" className="btn-small" onClick={handleAddGroup} title="Add Group">
                            <Plus size={14} /> Group
                        </button>
                        {depth > 0 && (
                            <button type="button" className="btn-small-danger" onClick={onDelete} title="Delete Group">
                                <Trash2 size={14} />
                            </button>
                        )}
                    </div>
                </div>

                <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                    {currentCondition.conditions && currentCondition.conditions.map((child, index) => (
                        <RuleBuilder
                            key={index}
                            condition={child}
                            onChange={(newChild) => handleUpdateChild(index, newChild)}
                            onDelete={() => handleDeleteChild(index)}
                            depth={depth + 1}
                        />
                    ))}
                    {(!currentCondition.conditions || currentCondition.conditions.length === 0) && (
                        <div style={{ color: '#64748b', fontSize: '0.8rem', fontStyle: 'italic', marginLeft: '20px' }}>
                            No conditions. Always true.
                        </div>
                    )}
                </div>
            </div>
        );
    }

    // Leaf Node (Single Condition)
    return (
        <div style={{
            marginLeft: depth * 20 + 'px',
            display: 'flex',
            alignItems: 'center',
            gap: '10px',
            background: 'rgba(0,0,0,0.2)',
            padding: '8px',
            borderRadius: '4px'
        }}>
            {depth > 0 && <CornerDownRight size={16} color="#94a3b8" />}

            <input
                className="input-field"
                placeholder="Field Name"
                value={currentCondition.field}
                onChange={(e) => handleFieldChange('field', e.target.value)}
                style={{ flex: 1 }}
                list="field-options"
            />
            <datalist id="field-options">
                {ALL_FIELDS.map(field => (
                    <option key={field} value={field} />
                ))}
            </datalist>

            <select
                className="input-field"
                value={currentCondition.operator}
                onChange={(e) => handleFieldChange('operator', e.target.value)}
                style={{ width: '120px' }}
            >
                <option value="equals">Equals</option>
                <option value="not_equals">Not Equals</option>
                <option value="contains">Contains</option>
                <option value="does_not_contain">Does Not Contain</option>
                <option value="begins_with">Begins With</option>
                <option value="ends_with">Ends With</option>
                <option value="is_blank">Is Blank</option>
                <option value="is_not_blank">Is Not Blank</option>
                <option value="regex">Regex</option>
            </select>
            {currentCondition.operator !== 'is_blank' && currentCondition.operator !== 'is_not_blank' && (
                <input
                    className="input-field"
                    placeholder="Value"
                    value={currentCondition.value}
                    onChange={(e) => handleFieldChange('value', e.target.value)}
                    style={{ flex: 1 }}
                />
            )}
            <button type="button" className="btn-small-danger" onClick={onDelete}>
                <Trash2 size={14} />
            </button>
        </div>
    );
};

export default RuleBuilder;
